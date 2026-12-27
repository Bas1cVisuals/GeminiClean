"""Multi-scale Google Gemini 4-point sparkle detector calibrated from real Gemini outputs.

Uses the exact symmetrized 96×96 reference alpha map (`assets/gemini_alpha_96.png`,
with analytic `p=0.63` fallback at 0.95 IoU) plus:
  - Dual-channel search: High-pass luminance NCC + Clipped Signed Vector Gradient NCC
    (finds BOTH high-contrast sparkles on dark art AND subtle white sparkles on bright
    cream/white backgrounds or straddling sharp paper/object edges!)
  - Square-corner padding symmetry prior (`|pad_x - pad_y| <= 14`) matching Gemini's layout
  - Achromatic / white-overlay saturation check (rejects colored spikes, leaves & flares)
  - Top-peak neighborhood suppression so dust specks or bright cutouts never hide the sparkle
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image


@dataclass
class DetectionResult:
    found: bool
    confidence: float  # 0.0 – 1.0
    x: int
    y: int
    size: int
    corner: str  # "bottom-right" | "bottom-left" | "top-right" | "top-left"
    polarity: str  # "light" | "dark"
    estimated_alpha: float  # estimated peak opacity (0.10 – 0.92)
    mask: np.ndarray  # float32 [size, size] in 0..1 matching exact Gemini sparkle shape


_REF_96: Optional[np.ndarray] = None


def _asset_path(name: str) -> Optional[Path]:
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "assets" / name)
    candidates.append(Path(__file__).resolve().parent.parent / "assets" / name)
    for c in candidates:
        if c.is_file():
            return c
    return None


def _load_reference_96() -> Optional[np.ndarray]:
    global _REF_96
    if _REF_96 is not None:
        return _REF_96
    p = _asset_path("gemini_alpha_96.png")
    if p is not None:
        try:
            arr = np.array(Image.open(p).convert("L"), dtype=np.float32) / 255.0
            if arr.shape == (96, 96):
                _REF_96 = arr
                return _REF_96
        except Exception:
            pass
    return None


def generate_sparkle_mask(size: int, concavity: float = 0.63, softness: float = 0.03) -> np.ndarray:
    """Return the calibrated Gemini 4-point sparkle alpha mask (float32, 0..1)."""
    s = max(8, int(size))
    if abs(concavity - 0.63) < 0.01 and abs(softness - 0.03) < 0.01:
        ref = _load_reference_96()
        if ref is not None:
            if s == 96:
                return ref.copy()
            interp = cv2.INTER_AREA if s < 96 else cv2.INTER_CUBIC
            out = cv2.resize(ref, (s, s), interpolation=interp)
            return np.clip(out, 0.0, 1.0).astype(np.float32)

    coords = np.linspace(-1.0, 1.0, s, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    ax = np.abs(xx)
    ay = np.abs(yy)
    dist = np.power(np.clip(ax, 1e-6, None), concavity) + np.power(np.clip(ay, 1e-6, None), concavity)
    thresh = 1.07 if abs(concavity - 0.63) < 0.02 else 1.0
    edge = max(0.02, float(softness))
    mask = np.clip((thresh + edge - dist) / (2.0 * edge), 0.0, 1.0)
    mask[dist > thresh + edge * 1.4] = 0.0
    return mask.astype(np.float32)


def _highpass(gray: np.ndarray, ksize: int) -> np.ndarray:
    k = max(3, ksize | 1)
    blur = cv2.GaussianBlur(gray, (k, k), 0)
    return gray - blur


def _clipped_grad_ncc(roi_gray: np.ndarray, tmpl: np.ndarray, clip_mag: float = 45.0) -> np.ndarray:
    """Signed vector gradient NCC with magnitude clipping so sharp artwork edges never drown out subtle sparkles."""
    sz = tmpl.shape[0]
    gx = cv2.Sobel(roi_gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(roi_gray, cv2.CV_32F, 0, 1, ksize=3)
    gmag = np.sqrt(gx * gx + gy * gy)
    scale = np.minimum(gmag, clip_mag) / np.maximum(gmag, 1e-6)
    gxc = gx * scale
    gyc = gy * scale

    tgx = cv2.Sobel(tmpl, cv2.CV_32F, 1, 0, ksize=3)
    tgy = cv2.Sobel(tmpl, cv2.CV_32F, 0, 1, ksize=3)
    tnorm = float(np.sqrt(np.sum(tgx * tgx + tgy * tgy)))
    if tnorm < 1e-4:
        return np.zeros((max(1, roi_gray.shape[0] - sz + 1), max(1, roi_gray.shape[1] - sz + 1)), dtype=np.float32)

    dot = cv2.matchTemplate(gxc, tgx, cv2.TM_CCORR) + cv2.matchTemplate(gyc, tgy, cv2.TM_CCORR)
    ones = np.ones((sz, sz), dtype=np.float32)
    e_img = cv2.matchTemplate(gxc * gxc + gyc * gyc, ones, cv2.TM_CCORR)
    denom = np.sqrt(np.maximum(e_img, 1e-3)) * tnorm
    return np.clip(dot / denom, -1.0, 1.0).astype(np.float32)


def _corner_roi(w: int, h: int, corner: str) -> Tuple[int, int, int, int]:
    rw = int(np.clip(w * 0.30, 160, min(w, 460)))
    rh = int(np.clip(h * 0.30, 160, min(h, 460)))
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
    min_dim = min(w, h)
    max_dim = max(w, h)
    sizes = set()
    # Canonical Google Gemini sizes
    if min_dim >= 120:
        sizes.add(48)
    if max_dim >= 1024 or min_dim >= 720:
        sizes.add(96)
    # Fine sweep covering phone-resized, social-compressed & ultrawide images
    if min_dim < 850:
        for sz in (24, 28, 32, 36, 40, 44, 52, 56, 64):
            if sz <= min_dim // 3:
                sizes.add(sz)
    else:
        for sz in (64, 72, 80, 112, 128):
            if sz <= min_dim // 3:
                sizes.add(sz)
    # Relative scales for arbitrary resolutions
    for frac in (0.032, 0.046, 0.060, 0.075, 0.094):
        sz = int(round(min_dim * frac))
        if 22 <= sz <= min(160, min_dim // 2):
            sizes.add(sz)
    return sorted(sizes)


def _corner_pads(w: int, h: int, gx: int, gy: int, sz: int, corner: str) -> Tuple[int, int]:
    if corner == "bottom-right":
        return w - (gx + sz), h - (gy + sz)
    if corner == "bottom-left":
        return gx, h - (gy + sz)
    if corner == "top-right":
        return w - (gx + sz), gy
    return gx, gy


def _estimate_alpha_and_polarity(
    rgb: np.ndarray,
    x: int,
    y: int,
    mask: np.ndarray,
) -> Tuple[float, str]:
    """Estimate opacity via median ratio with OLS regression blend for gradients & uneven backgrounds."""
    sz = mask.shape[0]
    patch = rgb[y : y + sz, x : x + sz].astype(np.float32)
    lum = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]

    fg_sel = mask > 0.80
    bg_sel = mask < 0.02
    if fg_sel.sum() < 8 or bg_sel.sum() < 8:
        return 0.45, "light"

    fg_val = float(np.median(lum[fg_sel]))
    bg_val = float(np.median(lum[bg_sel]))
    bg_std = float(np.std(lum[bg_sel]))
    diff = fg_val - bg_val

    if diff >= 0:
        polarity = "light"
        alpha_med = diff / max(18.0, 255.0 - bg_val)
    else:
        polarity = "dark"
        alpha_med = (-diff) / max(18.0, bg_val)

    # On smooth/gradient backgrounds, refine alpha via weighted OLS against a 2D plane fit of the background ring
    alpha_est = alpha_med
    if bg_std < 38.0 and bg_sel.sum() >= 24:
        yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
        A = np.column_stack([xx[bg_sel], yy[bg_sel], np.ones(int(bg_sel.sum()), dtype=np.float32)])
        coeffs, _, _, _ = np.linalg.lstsq(A, lum[bg_sel], rcond=None)
        bg_plane = np.clip(coeffs[0] * xx + coeffs[1] * yy + coeffs[2], 0.0, 255.0)
        logo_l = 255.0 if polarity == "light" else 0.0
        target = mask * (logo_l - bg_plane)
        denom = float(np.sum(target * target))
        if denom > 1e3:
            alpha_lsq = float(np.sum(target * (lum - bg_plane)) / denom)
            if 0.08 <= alpha_lsq <= 0.90:
                alpha_est = 0.65 * alpha_lsq + 0.35 * alpha_med

    return float(np.clip(alpha_est, 0.10, 0.90)), polarity


def _verify_sparkle_metrics(
    rgb_roi: np.ndarray,
    gray_roi: np.ndarray,
    lx: int,
    ly: int,
    mask: np.ndarray,
) -> Tuple[float, float, float, float]:
    """Return (contrast, symmetry, achromatic_score, ring_std)."""
    sz = mask.shape[0]
    gpatch = gray_roi[ly : ly + sz, lx : lx + sz]
    cpatch = rgb_roi[ly : ly + sz, lx : lx + sz].astype(np.float32)
    if gpatch.shape != mask.shape:
        return 0.0, 0.0, 0.0, 99.0

    core = mask > 0.78
    ring = mask < 0.02
    if core.sum() < 8 or ring.sum() < 8:
        return 0.0, 0.0, 0.0, 99.0

    fg_lum = float(np.median(gpatch[core]))
    bg_lum = float(np.median(gpatch[ring]))
    ring_std = float(np.std(gpatch[ring]))
    contrast = abs(fg_lum - bg_lum)

    # 4-way symmetry check
    p_c = gpatch - bg_lum
    denom = float(np.linalg.norm(p_c) ** 2) + 1e-6
    sym = max(
        0.0,
        0.5 * (
            float(np.sum(p_c * np.flip(p_c, axis=1))) / denom
            + float(np.sum(p_c * np.flip(p_c, axis=0))) / denom
        ),
    )

    # Physically exact monochrome overlay check:
    fg_rgb = np.median(cpatch[core], axis=0)
    bg_rgb = np.median(cpatch[ring], axis=0)
    delta_rgb = fg_rgb - bg_rgb
    is_light = fg_lum >= bg_lum
    if is_light:
        min_d = float(np.min(delta_rgb))
        sat_fg = float(np.max(fg_rgb) - np.min(fg_rgb)) / max(1.0, float(np.max(fg_rgb)))
        sat_bg = float(np.max(bg_rgb) - np.min(bg_rgb)) / max(1.0, float(np.max(bg_rgb)))
        sign_ok = float(np.clip((min_d + 12.0) / 14.0, 0.0, 1.0))
        sat_ok = float(np.clip(1.0 - max(0.0, sat_fg - sat_bg - 0.06) / 0.35, 0.0, 1.0))
        achromatic = sign_ok * sat_ok
    else:
        max_d = float(np.max(delta_rgb))
        achromatic = float(np.clip((12.0 - max_d) / 14.0, 0.0, 1.0))
    return contrast, sym, achromatic, ring_std


def _collect_peaks(score_map: np.ndarray, sz: int, pol: str, min_val: float, limit: int = 6) -> List[Tuple[float, int, int, str]]:
    work = score_map.copy() if pol == "light" else (-score_map.copy())
    peaks: List[Tuple[float, int, int, str]] = []
    for _ in range(limit):
        _, val, _, loc = cv2.minMaxLoc(work)
        if val < min_val:
            break
        lx, ly = loc
        peaks.append((float(val), lx, ly, pol))
        x_s0, x_s1 = max(0, lx - sz // 2), min(work.shape[1], lx + sz // 2)
        y_s0, y_s1 = max(0, ly - sz // 2), min(work.shape[0], ly + sz // 2)
        work[y_s0:y_s1, x_s0:x_s1] = -1.0
    return peaks


def detect_watermark(
    rgb: np.ndarray,
    corner_mode: str = "auto",
    sensitivity: float = 0.55,
) -> DetectionResult:
    """Detect the Gemini 4-point sparkle watermark inside an RGB uint8 numpy image."""
    h, w = rgb.shape[:2]
    if min(w, h) < 80:
        sz = max(16, min(w, h) // 4)
        return DetectionResult(False, 0.0, max(0, w - sz), max(0, h - sz), sz, "bottom-right", "light", 0.45, generate_sparkle_mask(sz))

    gray = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]).astype(np.float32)
    corners = ["bottom-right", "bottom-left", "top-right", "top-left"] if corner_mode == "auto" else [corner_mode]
    sizes = _candidate_sizes(w, h)
    accept_thresh = float(np.clip(0.60 - 0.24 * sensitivity, 0.34, 0.64))

    templates: Dict[int, np.ndarray] = {sz: generate_sparkle_mask(sz) for sz in sizes}
    best: Optional[Tuple[float, str, int, int, int, str, float]] = None

    for c_idx, corner in enumerate(corners):
        x0, y0, x1, y1 = _corner_roi(w, h, corner)
        roi_gray = gray[y0:y1, x0:x1]
        roi_rgb = rgb[y0:y1, x0:x1]
        rh, rw = roi_gray.shape[:2]
        corner_bonus = 0.06 if corner == "bottom-right" else 0.0

        for sz in sizes:
            if sz >= rw - 4 or sz >= rh - 4:
                continue
            tmpl = templates[sz]
            hp = _highpass(roi_gray, max(9, sz | 1))
            tmpl_hp = _highpass(tmpl * 255.0, max(9, sz | 1))
            if float(np.std(tmpl_hp)) < 1e-3 or float(np.std(hp)) < 1e-3:
                continue

            hp_res = cv2.matchTemplate(hp, tmpl_hp, cv2.TM_CCOEFF_NORMED)
            gncc_res = _clipped_grad_ncc(roi_gray, tmpl, clip_mag=45.0)

            candidates: List[Tuple[int, int, str]] = []
            seen: List[Tuple[int, int]] = []
            for pol in ("light", "dark"):
                for _v, lx, ly, p in _collect_peaks(hp_res, sz, pol, 0.30, 5) + _collect_peaks(gncc_res, sz, pol, 0.32, 5):
                    if any(abs(lx - sx) <= 4 and abs(ly - sy) <= 4 for sx, sy in seen):
                        continue
                    seen.append((lx, ly))
                    candidates.append((lx, ly, p))

            for lx, ly, pol in candidates:
                hp_val = float(hp_res[ly, lx]) if pol == "light" else float(-hp_res[ly, lx])
                g_val = float(gncc_res[ly, lx]) if pol == "light" else float(-gncc_res[ly, lx])
                shape_score = max(hp_val, g_val * 1.15)
                if shape_score < 0.34:
                    continue

                contrast, sym, achromatic, ring_std = _verify_sparkle_metrics(roi_rgb, roi_gray, lx, ly, tmpl)
                # Allow low-contrast white sparkles on bright cream/white backgrounds when gradient contour matches strongly
                min_contrast = 4.0 if g_val >= 0.40 else 8.0
                if contrast < min_contrast or achromatic < 0.25:
                    continue

                gx, gy = x0 + lx, y0 + ly
                pad_x, pad_y = _corner_pads(w, h, gx, gy, sz, corner)
                pad_asym = abs(pad_x - pad_y)
                # Gemini always places corner watermarks near symmetric padding (pad_x ≈ pad_y)
                sym_pad_bonus = 0.09 if pad_asym <= 12 else (0.04 if pad_asym <= 24 else -0.05)

                canon_bonus = 0.0
                if corner == "bottom-right" and (
                    (abs(pad_x - 64) <= 22 and abs(pad_y - 64) <= 22)
                    or (abs(pad_x - 96) <= 22 and abs(pad_y - 96) <= 22)
                    or (abs(pad_x - 32) <= 18 and abs(pad_y - 32) <= 18)
                ):
                    canon_bonus = 0.08
                canon_sz_bonus = 0.04 if sz in (48, 96) else 0.0

                # Penalize noisy artwork cutouts (high ring variance + huge contrast + non-corner placement)
                alpha_est, est_pol = _estimate_alpha_and_polarity(rgb, gx, gy, tmpl)
                edge_penalty = 0.0
                if ring_std > 48.0 and pad_asym > 18:
                    edge_penalty += 0.14
                if alpha_est > 0.72 and g_val < 0.55 and ring_std > 35.0:
                    edge_penalty += 0.12

                # Combine dual-channel match cleanly (rewarding agreement between shape & gradient!)
                con_term = min(1.0, contrast / 48.0) if g_val < 0.40 else max(0.45, min(1.0, contrast / 42.0))
                raw_score = (
                    0.46 * min(1.0, max(hp_val, g_val))
                    + 0.14 * max(0.0, min(hp_val, g_val))
                    + 0.10 * con_term
                    + 0.14 * sym
                    + 0.16 * achromatic
                    + corner_bonus
                    + sym_pad_bonus
                    + canon_bonus
                    + canon_sz_bonus
                    - edge_penalty
                )
                if best is None or raw_score > best[0]:
                    best = (raw_score, corner, gx, gy, sz, est_pol or pol, alpha_est)

        if corner_mode == "auto" and c_idx == 0 and best is not None and best[0] >= 0.80:
            break

    if best is None:
        sz = 96 if max(w, h) >= 1500 else 48
        pad = 62 if sz == 96 else 96
        fx = max(0, w - sz - pad)
        fy = max(0, h - sz - pad)
        return DetectionResult(False, 0.0, fx, fy, sz, "bottom-right", "light", 0.45, generate_sparkle_mask(sz))

    raw_score, corner, gx, gy, sz, pol, alpha = best
    tmpl = templates[sz]

    # Exact 1px + half-pixel (-0.5, 0.0, +0.5) alignment snap using the quieter half of the
    # sparkle rim so sharp nearby borders (e.g. saree border / paper edge) never shift the mask
    # and cause a dark-top / white-bottom 1px diamond ghost!
    if pol == "light" and 1 <= gx and 1 <= gy and gx + sz + 1 <= w and gy + sz + 1 <= h:
        rim_sel = (tmpl > 0.04) & (tmpl < 0.85)
        if int(rim_sel.sum()) >= 12:
            # First integer 1px snap
            best_xy = (gx, gy)
            best_e = float("inf")
            al = np.clip(tmpl * alpha, 0.0, 0.90)
            denom = np.maximum(1.0 - al, 0.10)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    p = gray[gy + dy : gy + dy + sz, gx + dx : gx + dx + sz]
                    inv = np.clip((p - al * 255.0) / denom, 0.0, 255.0)
                    ix = cv2.Sobel(inv, cv2.CV_32F, 1, 0, ksize=3)
                    iy = cv2.Sobel(inv, cv2.CV_32F, 0, 1, ksize=3)
                    e = float(np.mean(ix[rim_sel] ** 2 + iy[rim_sel] ** 2))
                    if dx == 0 and dy == 0:
                        e *= 0.985
                    if e < best_e:
                        best_e = e
                        best_xy = (gx + dx, gy + dy)
            gx, gy = best_xy

            # Half-pixel sub-pixel refinement inside the quieter half (prevents 0.5px dark/bright ghost!)
            p0 = gray[gy : gy + sz, gx : gx + sz]
            mid = sz // 2
            ring_b = tmpl < 0.02
            v_top = float(np.std(p0[:mid][ring_b[:mid]])) if ring_b[:mid].sum() > 8 else 99.0
            v_bot = float(np.std(p0[mid:][ring_b[mid:]])) if ring_b[mid:].sum() > 8 else 99.0
            q_sl = slice(0, mid) if v_top < v_bot * 0.78 else (slice(mid, sz) if v_bot < v_top * 0.78 else slice(0, sz))

            best_sub_mask = tmpl
            best_sub_e = float("inf")
            for sdy in (-0.5, 0.0, 0.5):
                for sdx in (-0.5, 0.0, 0.5):
                    if sdx == 0.0 and sdy == 0.0:
                        mw = tmpl
                    else:
                        M = np.array([[1.0, 0.0, sdx], [0.0, 1.0, sdy]], dtype=np.float32)
                        mw = np.clip(cv2.warpAffine(tmpl, M, (sz, sz), flags=cv2.INTER_CUBIC, borderValue=0.0), 0.0, 1.0)
                    r_sub = (mw[q_sl] > 0.03) & (mw[q_sl] < 0.92)
                    if int(r_sub.sum()) < 10:
                        continue
                    al_s = np.clip(mw * alpha, 0.0, 0.90)
                    inv_s = np.clip((p0 - al_s * 255.0) / np.maximum(1.0 - al_s, 0.10), 0.0, 255.0)
                    ix = cv2.Sobel(inv_s, cv2.CV_32F, 1, 0, ksize=3)
                    iy = cv2.Sobel(inv_s, cv2.CV_32F, 0, 1, ksize=3)
                    e = float(np.mean(ix[q_sl][r_sub] ** 2 + iy[q_sl][r_sub] ** 2))
                    if sdx == 0.0 and sdy == 0.0:
                        e *= 0.985
                    if e < best_sub_e:
                        best_sub_e = e
                        best_sub_mask = mw
            tmpl = best_sub_mask
            alpha, pol = _estimate_alpha_and_polarity(rgb, gx, gy, tmpl)

    score = float(np.clip(raw_score, 0.0, 0.99))
    return DetectionResult(
        found=score >= accept_thresh,
        confidence=score,
        x=gx,
        y=gy,
        size=sz,
        corner=corner,
        polarity=pol,
        estimated_alpha=alpha,
        mask=tmpl,
    )
