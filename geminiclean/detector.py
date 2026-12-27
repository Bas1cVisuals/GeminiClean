"""Multi-scale Gemini 4-point concave sparkle watermark detector.

Searches canonical Gemini/Imagen corner coordinates first (fast & high precision),
then performs multi-scale normalized cross-correlation across the requested corner(s)
to handle resized, cropped, compressed, or light/dark translucent sparkles.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


@dataclass
class DetectionResult:
    found: bool
    confidence: float  # 0.0 – 1.0
    x: int
    y: int
    size: int
    corner: str  # "bottom-right" | "bottom-left" | "top-right" | "top-left"
    polarity: str  # "light" | "dark"
    estimated_alpha: float  # estimated peak opacity (0.10 – 0.85)
    mask: np.ndarray  # float32 [size, size] in 0..1 matching detected sparkle shape


def generate_sparkle_mask(size: int, concavity: float = 0.48, softness: float = 0.04) -> np.ndarray:
    """Generate a smooth Gemini-style 4-point concave diamond/star alpha mask (float32, 0..1).

    Matches Google Gemini's canonical astroid-like sparkle curve: |x|^p + |y|^p <= 1.
    """
    s = max(8, int(size))
    coords = np.linspace(-1.0, 1.0, s, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    # Small margin so tip edges stay crisp without clipping
    ax = np.abs(xx) / 0.96
    ay = np.abs(yy) / 0.96
    dist = np.power(np.clip(ax, 1e-6, None), concavity) + np.power(np.clip(ay, 1e-6, None), concavity)
    # Soft anti-aliased edge transition around dist == 1.0
    edge = max(0.02, float(softness))
    mask = np.clip((1.0 + edge - dist) / (2.0 * edge), 0.0, 1.0)
    # Ensure exact 0 outside bounding radius
    mask[dist > 1.0 + edge * 1.4] = 0.0
    return mask.astype(np.float32)


def _highpass(gray: np.ndarray, ksize: int) -> np.ndarray:
    """Remove slow lighting gradients so translucent sparkles pop sharply."""
    k = max(3, ksize | 1)
    blur = cv2.GaussianBlur(gray, (k, k), 0)
    return gray - blur


def _corner_roi(w: int, h: int, corner: str) -> Tuple[int, int, int, int]:
    """Return (x0, y0, x1, y1) search box covering ~26% of image width/height (capped)."""
    rw = int(np.clip(w * 0.28, 120, min(w, 460)))
    rh = int(np.clip(h * 0.28, 120, min(h, 460)))
    if corner == "bottom-right":
        return w - rw, h - rh, w, h
    if corner == "bottom-left":
        return 0, h - rh, rw, h
    if corner == "top-right":
        return w - rw, 0, w, rh
    if corner == "top-left":
        return 0, 0, rw, rh
    return w - rw, h - rh, w, h


def _candidate_sizes(w: int, h: int) -> List[int]:
    """Build multi-scale candidate sparkle sizes covering canonical 48/96px & resized images."""
    min_dim = min(w, h)
    sizes = set()
    # Canonical Google Gemini sizes
    if min_dim >= 120:
        sizes.add(48)
    if max(w, h) >= 1024 or min_dim >= 720:
        sizes.add(96)
    # Relative scales from ~2.4% to ~11.5% of min dimension
    for frac in (0.028, 0.036, 0.045, 0.055, 0.066, 0.078, 0.092, 0.108):
        sz = int(round(min_dim * frac))
        if 20 <= sz <= min(180, min_dim // 2):
            sizes.add(sz)
    return sorted(sizes)


def _estimate_alpha_and_polarity(
    rgb: np.ndarray,
    x: int,
    y: int,
    mask: np.ndarray,
) -> Tuple[float, str]:
    """Estimate sparkle opacity (alpha) & polarity ('light' or 'dark') from local luminance."""
    sz = mask.shape[0]
    patch = rgb[y : y + sz, x : x + sz].astype(np.float32)
    lum = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]

    fg_sel = mask > 0.72
    bg_sel = mask < 0.05
    if fg_sel.sum() < 10 or bg_sel.sum() < 10:
        return 0.42, "light"

    fg_val = float(np.median(lum[fg_sel]))
    bg_val = float(np.median(lum[bg_sel]))
    diff = fg_val - bg_val

    if diff >= 0:
        polarity = "light"
        denom = max(25.0, 255.0 - bg_val)
        alpha = diff / denom
    else:
        polarity = "dark"
        denom = max(25.0, bg_val)
        alpha = (-diff) / denom

    alpha = float(np.clip(alpha, 0.12, 0.88))
    return alpha, polarity


def _verify_shape_contrast(gray_roi: np.ndarray, lx: int, ly: int, mask: np.ndarray) -> Tuple[float, float]:
    """Compute sparkle interior-vs-ring contrast & symmetry score to reject random text/edges."""
    sz = mask.shape[0]
    patch = gray_roi[ly : ly + sz, lx : lx + sz]
    if patch.shape != mask.shape:
        return 0.0, 0.0

    # Inner core vs immediate surrounding ring
    core = mask > 0.65
    ring = mask < 0.08
    if core.sum() < 8 or ring.sum() < 8:
        return 0.0, 0.0

    fg = float(np.median(patch[core]))
    bg = float(np.median(patch[ring]))
    contrast = abs(fg - bg)

    # Symmetry check: Gemini sparkle is strongly 4-way symmetric
    p_centered = patch - bg
    h_flip = np.flip(p_centered, axis=1)
    v_flip = np.flip(p_centered, axis=0)
    denom = float(np.linalg.norm(p_centered) ** 2) + 1e-6
    sym_h = float(np.sum(p_centered * h_flip)) / denom
    sym_v = float(np.sum(p_centered * v_flip)) / denom
    sym = max(0.0, (sym_h + sym_v) * 0.5)
    return contrast, sym


def _fit_bg_plane(rgb: np.ndarray, x: int, y: int, sz: int) -> Tuple[np.ndarray, float]:
    """Fit a smooth 2D linear luminance plane from the outer border ring (handles gradients & flat bg)."""
    h, w = rgb.shape[:2]
    rpad = max(4, int(round(sz * 0.14)))
    y0, y1 = max(0, y - rpad), min(h, y + sz + rpad)
    x0, x1 = max(0, x - rpad), min(w, x + sz + rpad)
    patch = rgb[y0:y1, x0:x1].astype(np.float32)
    lum = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]

    iy0, iy1 = max(0, y - y0), min(y1 - y0, y + sz - y0)
    ix0, ix1 = max(0, x - x0), min(x1 - x0, x + sz - x0)
    sel = np.ones(lum.shape, dtype=bool)
    sel[iy0:iy1, ix0:ix1] = False

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    bx, by, bz = xx[sel], yy[sel], lum[sel]
    if bz.size < 12:
        med = float(np.median(lum))
        return np.full((iy1 - iy0, ix1 - ix0), med, dtype=np.float32), 20.0

    # Least-squares plane: z = c0*x + c1*y + c2
    A = np.column_stack([bx - x, by - y, np.ones_like(bx)])
    coeffs, _, _, _ = np.linalg.lstsq(A, bz, rcond=None)
    ring_fit = A @ coeffs
    bg_std = float(np.std(bz - ring_fit))

    gy, gx = np.mgrid[y : y + (iy1 - iy0), x : x + (ix1 - ix0)].astype(np.float32)
    plane = coeffs[0] * (gx - x) + coeffs[1] * (gy - y) + coeffs[2]
    return np.clip(plane, 0.0, 255.0).astype(np.float32), bg_std


def _refine_sparkle_fit(rgb: np.ndarray, det: DetectionResult) -> DetectionResult:
    """Test multiple Gemini sparkle concavities & softnesses against a local 2D background plane."""
    h, w = rgb.shape[:2]
    x, y, sz = det.x, det.y, det.size
    x2, y2 = min(w, x + sz), min(h, y + sz)
    if x2 - x < 12 or y2 - y < 12:
        return det
    bg_plane, _ = _fit_bg_plane(rgb, x, y, sz)
    patch = rgb[y:y2, x:x2].astype(np.float32)
    lum = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]

    best_rmse = float("inf")
    best_det = det
    for conc in (0.46, 0.48, 0.54, 0.62, 0.72, 0.84):
        for soft in (0.04, 0.10, 0.18):
            m = generate_sparkle_mask(sz, concavity=conc, softness=soft)
            alpha, pol = _estimate_alpha_and_polarity(rgb, x, y, m)
            logo_val = 255.0 if pol == "light" else 0.0
            a = np.clip(m[: y2 - y, : x2 - x] * alpha, 0.0, 0.92)
            rec = np.clip((lum - a * logo_val) / np.maximum(0.08, 1.0 - a), 0.0, 255.0)
            rmse = float(np.sqrt(np.mean((rec - bg_plane) ** 2)))
            if rmse < best_rmse:
                best_rmse = rmse
                best_det = DetectionResult(
                    found=det.found,
                    confidence=det.confidence,
                    x=x,
                    y=y,
                    size=sz,
                    corner=det.corner,
                    polarity=pol,
                    estimated_alpha=alpha,
                    mask=m,
                )
    return best_det


def detect_watermark(
    rgb: np.ndarray,
    corner_mode: str = "auto",
    sensitivity: float = 0.55,
) -> DetectionResult:
    """Detect the Gemini 4-point sparkle watermark inside an RGB uint8 numpy image.

    corner_mode: "auto" | "bottom-right" | "bottom-left" | "top-right" | "top-left"
    sensitivity: 0.0 (strict) – 1.0 (aggressive)
    """
    h, w = rgb.shape[:2]
    if min(w, h) < 80:
        sz = max(16, min(w, h) // 4)
        return DetectionResult(False, 0.0, max(0, w - sz), max(0, h - sz), sz, "bottom-right", "light", 0.42, generate_sparkle_mask(sz))

    gray = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]).astype(np.float32)

    if corner_mode == "auto":
        corners = ["bottom-right", "bottom-left", "top-right", "top-left"]
    else:
        corners = [corner_mode]

    sizes = _candidate_sizes(w, h)
    # Threshold moves smoothly with user sensitivity slider
    accept_thresh = float(np.clip(0.58 - 0.24 * sensitivity, 0.30, 0.62))

    # Build reusable templates
    templates: Dict[int, np.ndarray] = {sz: generate_sparkle_mask(sz) for sz in sizes}
    best: Optional[Tuple[float, str, int, int, int, str, float]] = None

    for c_idx, corner in enumerate(corners):
        x0, y0, x1, y1 = _corner_roi(w, h, corner)
        roi_gray = gray[y0:y1, x0:x1]
        rh, rw = roi_gray.shape[:2]
        # Slight prior favoring bottom-right (Gemini's canonical position)
        corner_bonus = 0.06 if corner == "bottom-right" else 0.0

        for sz in sizes:
            if sz >= rw - 4 or sz >= rh - 4:
                continue
            tmpl = templates[sz]
            hp = _highpass(roi_gray, max(9, sz | 1))
            tmpl_hp = _highpass(tmpl * 255.0, max(9, sz | 1))
            if float(np.std(tmpl_hp)) < 1e-3 or float(np.std(hp)) < 1e-3:
                continue

            res = cv2.matchTemplate(hp, tmpl_hp, cv2.TM_CCOEFF_NORMED)
            # Check both positive (light sparkle) and negative (dark sparkle)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
            for val, loc, pol in ((max_val, max_loc, "light"), (-min_val, min_loc, "dark")):
                if val < 0.26:
                    continue
                lx, ly = loc
                contrast, sym = _verify_shape_contrast(roi_gray, lx, ly, tmpl)
                if contrast < 6.0:
                    continue
                # Slight bonus near canonical Gemini corner padding (~sz * 0.67 from edges)
                gx, gy = x0 + lx, y0 + ly
                dist_right = abs((w - (gx + sz)) - round(sz * 0.67))
                dist_bottom = abs((h - (gy + sz)) - round(sz * 0.67))
                canon_bonus = 0.0
                if corner == "bottom-right" and dist_right <= max(18, sz * 0.45) and dist_bottom <= max(18, sz * 0.45):
                    canon_bonus = 0.07

                raw_score = 0.58 * float(val) + 0.22 * min(1.0, contrast / 48.0) + 0.20 * sym + corner_bonus + canon_bonus

                if best is None or raw_score > best[0]:
                    alpha, est_pol = _estimate_alpha_and_polarity(rgb, gx, gy, tmpl)
                    best = (raw_score, corner, gx, gy, sz, est_pol or pol, alpha)

        # Fast-path: strong canonical match in bottom-right skips scanning other corners
        if corner_mode == "auto" and c_idx == 0 and best is not None and best[0] >= 0.72:
            break

    if best is None:
        # Canonical Gemini fallback box so manual/forced removal always starts in the right spot
        sz = 96 if min(w, h) >= 1024 else 48
        pad = 64 if sz == 96 else 32
        fx = max(0, w - sz - pad)
        fy = max(0, h - sz - pad)
        return DetectionResult(False, 0.0, fx, fy, sz, "bottom-right", "light", 0.42, generate_sparkle_mask(sz))

    raw_score, corner, gx, gy, sz, pol, alpha = best
    score = float(np.clip(raw_score, 0.0, 0.99))
    found = score >= accept_thresh
    initial = DetectionResult(
        found=found,
        confidence=score,
        x=gx,
        y=gy,
        size=sz,
        corner=corner,
        polarity=pol,
        estimated_alpha=alpha,
        mask=templates[sz],
    )
    return _refine_sparkle_fit(rgb, initial) if found else initial
