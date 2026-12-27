"""Dual-engine Gemini watermark remover:
  1. Reverse Alpha-Blending: mathematically inverts translucent white/dark sparkle overlays
     so underlying photo grain, texture, and sharp edges stay intact with zero blur.
  2. Smart Inpainting (Telea / Navier-Stokes): cleanly removes opaque, colored, heavily
     compressed, or user-brushed logos with feathered boundary blending.
  3. Hybrid Mode: runs reverse alpha-blending first, then applies subtle edge polish along
     only the sparkle rim to erase JPEG ringing artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from geminiclean.detector import DetectionResult, detect_watermark, generate_sparkle_mask


@dataclass
class RemoveOptions:
    mode: str = "auto"  # "auto" | "alpha" | "inpaint" | "hybrid"
    corner_mode: str = "auto"  # "auto" | "bottom-right" | "bottom-left" | "top-right" | "top-left"
    sensitivity: float = 0.55  # 0.0 – 1.0
    alpha_strength: float = 1.0  # 0.4 – 1.6 multiplier on estimated alpha
    mask_padding: int = 2  # extra px dilation around sparkle edge
    inpaint_radius: int = 4  # Telea/NS radius (2 – 12 px)
    force_remove: bool = False  # remove at best/canonical box even if confidence < threshold


@dataclass
class RemoveResult:
    image: np.ndarray  # cleaned RGB uint8
    detection: DetectionResult
    method_used: str  # "reverse-alpha" | "inpaint" | "hybrid" | "manual-inpaint" | "skipped"
    applied: bool


def _reverse_alpha_blend(
    rgb: np.ndarray,
    det: DetectionResult,
    strength: float,
) -> np.ndarray:
    """Invert I_wm = alpha * C_logo + (1 - alpha) * I_orig inside the detected sparkle box."""
    out = rgb.copy()
    h, w = rgb.shape[:2]
    x, y, sz = det.x, det.y, det.size
    x2, y2 = min(w, x + sz), min(h, y + sz)
    if x2 <= x or y2 <= y:
        return out

    mask = det.mask[: y2 - y, : x2 - x]
    alpha = np.clip(mask * det.estimated_alpha * float(strength), 0.0, 0.90)[:, :, None]
    logo_color = 255.0 if det.polarity == "light" else 0.0

    patch = out[y:y2, x:x2].astype(np.float32)
    denom = np.maximum(1.0 - alpha, 0.10)
    recovered = (patch - alpha * logo_color) / denom
    recovered = np.clip(recovered, 0.0, 255.0)

    # Blend smoothly only where sparkle mask > 0
    blend_w = np.clip(mask * 1.15, 0.0, 1.0)[:, :, None]
    out[y:y2, x:x2] = np.clip(recovered * blend_w + patch * (1.0 - blend_w), 0.0, 255.0).astype(np.uint8)
    return out


def _build_feathered_mask(h: int, w: int, det: DetectionResult, padding: int) -> np.ndarray:
    full = np.zeros((h, w), dtype=np.uint8)
    x, y, sz = det.x, det.y, det.size
    x2, y2 = min(w, x + sz), min(h, y + sz)
    if x2 <= x or y2 <= y:
        return full
    m = (det.mask[: y2 - y, : x2 - x] > 0.12).astype(np.uint8) * 255
    if padding > 0:
        k = max(3, (padding * 2) | 1)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        m = cv2.dilate(m, kernel, iterations=1)
    full[y:y2, x:x2] = m
    return full


def _smart_inpaint(
    rgb: np.ndarray,
    binary_mask: np.ndarray,
    radius: int,
) -> np.ndarray:
    if int(binary_mask.sum()) == 0:
        return rgb.copy()
    r = int(np.clip(radius, 2, 16))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    # Run Telea (fast & sharp on edges) and blend with Navier-Stokes for smooth gradients
    inp_t = cv2.inpaint(bgr, binary_mask, r, cv2.INPAINT_TELEA)
    inp_ns = cv2.inpaint(bgr, binary_mask, r, cv2.INPAINT_NS)
    blended = cv2.addWeighted(inp_t, 0.65, inp_ns, 0.35, 0)

    # Soft feathering prevents visible seam around mask contour
    soft = cv2.GaussianBlur(binary_mask.astype(np.float32) / 255.0, (5, 5), 0)[:, :, None]
    out_bgr = (blended.astype(np.float32) * soft + bgr.astype(np.float32) * (1.0 - soft)).clip(0, 255).astype(np.uint8)
    return cv2.cvtColor(out_bgr, cv2.COLOR_BGR2RGB)


def _hybrid_polish(
    rgb: np.ndarray,
    det: DetectionResult,
    strength: float,
    padding: int,
    radius: int,
) -> np.ndarray:
    """Invert sparkle mathematically, then gently inpaint only the high-contrast rim ring."""
    alpha_done = _reverse_alpha_blend(rgb, det, strength)
    h, w = rgb.shape[:2]
    ring = np.zeros((h, w), dtype=np.uint8)
    x, y, sz = det.x, det.y, det.size
    x2, y2 = min(w, x + sz), min(h, y + sz)
    if x2 > x and y2 > y:
        m = det.mask[: y2 - y, : x2 - x]
        # Rim ring where anti-aliasing + JPEG compression ringing concentrate
        edge = ((m > 0.03) & (m < 0.78)).astype(np.uint8) * 255
        if padding > 0:
            k = max(3, (padding * 2) | 1)
            edge = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)), iterations=1)
        ring[y:y2, x:x2] = edge
    return _smart_inpaint(alpha_done, ring, max(3, radius))


def remove_watermark(
    rgb: np.ndarray,
    options: Optional[RemoveOptions] = None,
    manual_mask: Optional[np.ndarray] = None,
    cached_detection: Optional[DetectionResult] = None,
) -> RemoveResult:
    """Detect and remove a Gemini sparkle watermark (plus optional manual brush mask)."""
    opts = options or RemoveOptions()
    det = cached_detection or detect_watermark(rgb, corner_mode=opts.corner_mode, sensitivity=opts.sensitivity)
    working = rgb.copy()
    applied = False
    method = "skipped"

    if det.found or opts.force_remove:
        mode = opts.mode
        if mode == "auto":
            # Opaque/extreme-contrast sparkles use inpaint; translucent sparkles use exact reverse alpha
            if det.estimated_alpha >= 0.72:
                mode = "inpaint"
            elif det.confidence >= 0.62:
                mode = "hybrid"
            else:
                mode = "alpha"

        if mode == "alpha":
            working = _reverse_alpha_blend(working, det, opts.alpha_strength)
            method = "reverse-alpha"
            applied = True
        elif mode == "inpaint":
            mask = _build_feathered_mask(working.shape[0], working.shape[1], det, opts.mask_padding)
            working = _smart_inpaint(working, mask, opts.inpaint_radius)
            method = "inpaint"
            applied = True
        else:  # hybrid
            working = _hybrid_polish(working, det, opts.alpha_strength, opts.mask_padding, opts.inpaint_radius)
            method = "hybrid"
            applied = True

    # Apply optional user-painted manual brush mask for extra logos/text
    if manual_mask is not None and manual_mask.shape[:2] == working.shape[:2] and int(manual_mask.sum()) > 0:
        clean_manual = (manual_mask > 0).astype(np.uint8) * 255
        if opts.mask_padding > 0:
            k = max(3, (opts.mask_padding * 2) | 1)
            clean_manual = cv2.dilate(clean_manual, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)), iterations=1)
        working = _smart_inpaint(working, clean_manual, opts.inpaint_radius)
        method = "manual-inpaint" if not applied else f"{method}+manual"
        applied = True

    return RemoveResult(image=working, detection=det, method_used=method, applied=applied)


def create_synthetic_sparkle_image(
    base_rgb: np.ndarray,
    size: int = 96,
    pad: int = 64,
    alpha: float = 0.45,
) -> np.ndarray:
    """Helper for testing: overlay a realistic translucent Gemini 4-point sparkle."""
    out = base_rgb.copy().astype(np.float32)
    h, w = out.shape[:2]
    x = max(0, w - size - pad)
    y = max(0, h - size - pad)
    m = generate_sparkle_mask(size)[:, :, None] * float(alpha)
    out[y : y + size, x : x + size] = m * 255.0 + (1.0 - m) * out[y : y + size, x : x + size]
    return np.clip(out, 0, 255).astype(np.uint8)
