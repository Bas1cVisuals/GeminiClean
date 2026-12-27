"""Automated verification suite for GeminiClean detection, removal, and metadata stripping."""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from geminiclean.detector import detect_watermark, generate_sparkle_mask
from geminiclean.metadata import inspect_metadata
from geminiclean.pipeline import process_image_file
from geminiclean.remover import RemoveOptions, create_synthetic_sparkle_image, remove_watermark


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    mse = float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))
    if mse < 1e-6:
        return 99.0
    return 10.0 * math.log10((255.0 ** 2) / mse)


def make_scene(w: int, h: int, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.clip(28 + 140 * (xx / w) + 40 * np.sin(yy / 75.0), 0, 255)
    g = np.clip(36 + 110 * (yy / h) + 30 * np.cos(xx / 90.0), 0, 255)
    b = np.clip(62 + 120 * (1.0 - xx / w) + 25 * np.sin((xx + yy) / 110.0), 0, 255)
    img = np.stack([r, g, b], axis=2)
    noise = rng.normal(0.0, 2.2, size=img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def png_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def inject_png_ai_metadata(path: Path) -> None:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    insert_at = raw.find(b"IEND") - 4
    c2pa_chunk = png_chunk(b"caBX", b"jumb....c2pa.claim.Google Gemini Imagen trainedAlgorithmicMedia")
    txt_chunk = png_chunk(b"tEXt", b"Software\x00Google Gemini AI")
    xmp_body = b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta>Made with Google AI trainedAlgorithmicMedia</x:xmpmeta>"
    itxt_chunk = png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x00\x00\x00\x00" + xmp_body)
    path.write_bytes(raw[:insert_at] + c2pa_chunk + txt_chunk + itxt_chunk + raw[insert_at:])


def inject_jpeg_ai_metadata(path: Path) -> None:
    raw = path.read_bytes()
    assert raw[:2] == b"\xff\xd8"
    app11_payload = b"JP\x00\x01c2pa.manifest.Google Gemini"
    app11 = b"\xff\xeb" + struct.pack(">H", len(app11_payload) + 2) + app11_payload
    xmp_payload = b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta>DigitalSourceType trainedAlgorithmicMedia Made with Google AI</x:xmpmeta>"
    app1 = b"\xff\xe1" + struct.pack(">H", len(xmp_payload) + 2) + xmp_payload
    path.write_bytes(raw[:2] + app1 + app11 + raw[2:])


def main() -> None:
    # 1. Classic 1280x960 Gemini 96px sparkle in bottom-right
    base = make_scene(1280, 960, seed=11)
    wm = create_synthetic_sparkle_image(base, size=96, pad=64, alpha=0.45)

    det = detect_watermark(wm, corner_mode="auto", sensitivity=0.55)
    print(f"[DETECT 1280x960] found={det.found} conf={det.confidence:.3f} corner={det.corner} pos=({det.x},{det.y}) sz={det.size} alpha={det.estimated_alpha:.2f} pol={det.polarity}")
    assert det.found, "Failed to detect synthetic 96px Gemini sparkle"
    assert det.corner == "bottom-right"
    assert abs(det.x - (1280 - 96 - 64)) <= 6
    assert abs(det.y - (960 - 96 - 64)) <= 6

    sx, sy, sz = 1280 - 96 - 64, 960 - 96 - 64, 96
    p_before = psnr(base[sy : sy + sz, sx : sx + sz], wm[sy : sy + sz, sx : sx + sz])

    for mode in ("alpha", "hybrid", "inpaint"):
        res = remove_watermark(wm, options=RemoveOptions(mode=mode), cached_detection=det)
        p_after = psnr(base[sy : sy + sz, sx : sx + sz], res.image[sy : sy + sz, sx : sx + sz])
        print(f"  [{mode:7s}] applied={res.applied} method={res.method_used:13s} PSNR: {p_before:.2f} dB -> {p_after:.2f} dB")
        assert res.applied and p_after > p_before + 6.0, f"{mode} did not sufficiently recover pixels"

    # 2. 800x600 bottom-left 48px sparkle test
    base2 = make_scene(800, 600, seed=23)
    m48 = generate_sparkle_mask(48)[:, :, None] * 0.48
    wm2 = base2.copy().astype(np.float32)
    wm2[600 - 48 - 32 : 600 - 32, 32 : 80] = m48 * 255.0 + (1.0 - m48) * wm2[600 - 48 - 32 : 600 - 32, 32 : 80]
    wm2_u8 = np.clip(wm2, 0, 255).astype(np.uint8)
    det2 = detect_watermark(wm2_u8, corner_mode="auto", sensitivity=0.55)
    print(f"[DETECT 800x600 BL] found={det2.found} conf={det2.confidence:.3f} corner={det2.corner} sz={det2.size}")
    assert det2.found and det2.corner == "bottom-left"

    # 3. Metadata detection & full stripping (PNG + JPEG)
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        out_dir = tdir / "cleaned"

        png_in = tdir / "gemini_sample.png"
        Image.fromarray(wm).save(png_in, format="PNG")
        inject_png_ai_metadata(png_in)
        r_png = process_image_file(png_in, out_dir)
        print(f"[META PNG] before={r_png.before_meta.ai_flags_count} AI flags (c2pa={r_png.before_meta.has_c2pa}, xmp={r_png.before_meta.has_xmp}) -> after={r_png.after_meta.ai_flags_count} (c2pa={r_png.after_meta.has_c2pa}, xmp={r_png.after_meta.has_xmp})")
        assert r_png.before_meta.has_c2pa and r_png.before_meta.ai_flags_count >= 2
        assert r_png.after_meta.ai_flags_count == 0 and not r_png.after_meta.has_c2pa and not r_png.after_meta.has_xmp

        jpg_in = tdir / "gemini_photo.jpg"
        Image.fromarray(wm).save(jpg_in, format="JPEG", quality=92)
        inject_jpeg_ai_metadata(jpg_in)
        r_jpg = process_image_file(jpg_in, out_dir)
        print(f"[META JPG] before={r_jpg.before_meta.ai_flags_count} AI flags (c2pa={r_jpg.before_meta.has_c2pa}, xmp={r_jpg.before_meta.has_xmp}) -> after={r_jpg.after_meta.ai_flags_count} (c2pa={r_jpg.after_meta.has_c2pa}, xmp={r_jpg.after_meta.has_xmp})")
        assert r_jpg.before_meta.has_c2pa and r_jpg.before_meta.has_xmp
        assert r_jpg.after_meta.ai_flags_count == 0 and not r_jpg.after_meta.has_c2pa and not r_jpg.after_meta.has_xmp

        # Double-check saved WEBP output format conversion
        r_webp = process_image_file(png_in, out_dir, output_format="webp", suffix="_w")
        assert r_webp.output_path.suffix == ".webp" and r_webp.after_meta.ai_flags_count == 0
        print(f"[CONVERT WEBP] ok size={r_webp.bytes_after:,} bytes, AI flags={r_webp.after_meta.ai_flags_count}")

    print("ALL GEMINICLEAN ENGINE TESTS PASSED!")


if __name__ == "__main__":
    main()
