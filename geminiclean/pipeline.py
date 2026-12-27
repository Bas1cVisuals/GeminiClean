"""End-to-end processing pipeline for single images and batch folders."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageOps

from geminiclean.metadata import MetadataReport, inspect_metadata, save_clean_image
from geminiclean.remover import RemoveOptions, RemoveResult, remove_watermark

SUPPORTED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".jfif", ".webp", ".avif",
    ".bmp", ".tif", ".tiff", ".ico", ".gif", ".heic", ".heif",
}

try:
    import pillow_heif  # type: ignore[import-not-found]
    pillow_heif.register_heif_opener()
except Exception:
    pass


@dataclass
class LoadedImage:
    path: Path
    rgb: np.ndarray  # upright RGB uint8
    alpha_channel: Optional[np.ndarray]  # preserved alpha if input had transparency
    icc_profile: Optional[bytes]
    metadata: MetadataReport


@dataclass
class ProcessResult:
    input_path: Path
    output_path: Path
    before_meta: MetadataReport
    after_meta: MetadataReport
    remove_result: RemoveResult
    bytes_before: int
    bytes_after: int


def load_image(path: str | Path) -> LoadedImage:
    """Load any supported image upright (applying EXIF Orientation) while capturing raw metadata."""
    p = Path(path)
    meta = inspect_metadata(p)
    with Image.open(p) as im:
        icc = im.info.get("icc_profile")
        upright = ImageOps.exif_transpose(im)
        has_alpha = upright.mode in ("RGBA", "LA") or ("transparency" in upright.info)
        if has_alpha:
            rgba = upright.convert("RGBA")
            arr = np.array(rgba, dtype=np.uint8)
            rgb = arr[:, :, :3].copy()
            alpha = arr[:, :, 3].copy()
        else:
            rgb = np.array(upright.convert("RGB"), dtype=np.uint8)
            alpha = None
    return LoadedImage(path=p, rgb=rgb, alpha_channel=alpha, icc_profile=icc, metadata=meta)


def compose_pil(rgb: np.ndarray, alpha_channel: Optional[np.ndarray]) -> Image.Image:
    if alpha_channel is not None and alpha_channel.shape[:2] == rgb.shape[:2]:
        rgba = np.dstack([rgb, alpha_channel])
        return Image.fromarray(rgba, mode="RGBA")
    return Image.fromarray(rgb, mode="RGB")


def unique_output_path(input_path: Path, output_dir: Path, suffix: str = "_clean", out_ext: str = "") -> Path:
    ext = out_ext.strip().lstrip(".").lower() if out_ext else input_path.suffix.lstrip(".").lower()
    if ext == "jpeg":
        ext = "jpg"
    if ext == "jfif":
        ext = "jpg"
    if ext not in ("png", "jpg", "webp", "avif", "bmp", "tif", "tiff"):
        ext = "png"
    clean_suffix = suffix if suffix else "_clean"
    candidate = output_dir / f"{input_path.stem}{clean_suffix}.{ext}"
    if not candidate.exists():
        return candidate
    for i in range(1, 10000):
        c = output_dir / f"{input_path.stem}{clean_suffix}_{i}.{ext}"
        if not c.exists():
            return c
    return candidate


def process_image_file(
    input_path: str | Path,
    output_dir: str | Path,
    options: Optional[RemoveOptions] = None,
    strip_metadata: bool = True,
    keep_icc: bool = True,
    suffix: str = "_clean",
    output_format: str = "",
    jpeg_quality: int = 95,
    manual_mask: Optional[np.ndarray] = None,
) -> ProcessResult:
    """Load, detect & remove Gemini sparkle, strip all AI metadata, save cleanly, and re-audit."""
    loaded = load_image(input_path)
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)
    dest = unique_output_path(loaded.path, out_d, suffix=suffix, out_ext=output_format)

    rem = remove_watermark(loaded.rgb, options=options, manual_mask=manual_mask)
    pil_out = compose_pil(rem.image, loaded.alpha_channel)

    save_clean_image(
        pil_out,
        dest,
        source_icc=loaded.icc_profile if (keep_icc and strip_metadata) else None,
        keep_icc=keep_icc,
        output_format=output_format or None,
        jpeg_quality=jpeg_quality,
    )

    after_meta = inspect_metadata(dest)
    return ProcessResult(
        input_path=loaded.path,
        output_path=dest,
        before_meta=loaded.metadata,
        after_meta=after_meta,
        remove_result=rem,
        bytes_before=loaded.path.stat().st_size,
        bytes_after=dest.stat().st_size,
    )
