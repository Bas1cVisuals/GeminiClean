"""Procedural SVG vector icons for GeminiClean (crisp at 1x and high-DPI)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_PATHS = {
    "sparkle": '<path d="M12 2.5C12.9 7.8 16.2 11.1 21.5 12C16.2 12.9 12.9 16.2 12 21.5C11.1 16.2 7.8 12.9 2.5 12C7.8 11.1 11.1 7.8 12 2.5Z"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.6"/><path d="m21 15-4.5-4.5L7 20"/>',
    "trash": '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
    "shield": '<path d="M12 3 19 6v6c0 5-7 9-7 9s-7-4-7-9V6l7-3Z"/><path d="m9 12 2 2 4-4"/>',
    "brush": '<path d="m9.5 14.5 9.2-9.2a2 2 0 1 1 2.8 2.8l-9.2 9.2"/><path d="M9.5 14.5c-2.5-.5-4.5 1.3-4.5 4.2 0 .9-.7 1.7-1.5 1.8 1.5 1 4.5 1 6.2-.7 1.6-1.6 1.3-3.9-.2-5.3Z"/>',
    "save": '<path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M4.5 17v1.5a1.5 1.5 0 0 0 1.5 1.5h12a1.5 1.5 0 0 0 1.5-1.5V17"/>',
    "batch": '<path d="m4 8 8-4 8 4-8 4-8-4Z"/><path d="m4 12.5 8 4 8-4"/><path d="m4 17 8 4 8-4"/>',
    "box": '<rect x="4" y="4" width="16" height="16" rx="2" stroke-dasharray="3.2 2.4"/><circle cx="12" cy="12" r="2.2"/>',
    "eye": '<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>',
    "split": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M12 4v16"/>',
    "sliders": '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    "check": '<path d="m5 12.5 4.8 4.8L19.2 7.2"/>',
    "reset": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
}


def make_svg_icon(name: str, color: str = "#CBD5E1", size: int = 18) -> QIcon:
    body = _PATHS.get(name, _PATHS["sparkle"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.9" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    px = QPixmap(size * 2, size * 2)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    renderer.render(p)
    p.end()
    px.setDevicePixelRatio(2.0)
    return QIcon(px)


APP_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#141824"/>
      <stop offset="100%" stop-color="#0C0E14"/>
    </linearGradient>
    <linearGradient id="acc" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7C82F0"/>
      <stop offset="55%" stop-color="#5BA8D8"/>
      <stop offset="100%" stop-color="#3FC08A"/>
    </linearGradient>
  </defs>
  <rect x="10" y="10" width="236" height="236" rx="56" fill="url(#bg)" stroke="#2A3244" stroke-width="6"/>
  <path d="M128 46 C138 96 160 118 210 128 C160 138 138 160 128 210 C118 160 96 138 46 128 C96 118 118 96 128 46 Z" fill="url(#acc)"/>
  <line x1="68" y1="188" x2="188" y2="68" stroke="#0C0E14" stroke-width="20" stroke-linecap="round"/>
  <line x1="68" y1="188" x2="188" y2="68" stroke="#E6EAF2" stroke-width="10" stroke-linecap="round"/>
  <circle cx="192" cy="192" r="24" fill="#132A22" stroke="#3FC08A" stroke-width="5"/>
  <path d="M181 192 L189 200 L204 184" fill="none" stroke="#3FC08A" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def make_app_icon() -> QIcon:
    renderer = QSvgRenderer(QByteArray(APP_ICON_SVG.encode("utf-8")))
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        img = QImage(sz, sz, QImage.Format.Format_ARGB32)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        renderer.render(p)
        p.end()
        icon.addPixmap(QPixmap.fromImage(img))
    return icon


def save_icon_assets(assets_dir: Path) -> None:
    assets_dir.mkdir(parents=True, exist_ok=True)
    svg_path = assets_dir / "icon.svg"
    svg_path.write_text(APP_ICON_SVG, encoding="utf-8")

    renderer = QSvgRenderer(QByteArray(APP_ICON_SVG.encode("utf-8")))
    png_path = assets_dir / "icon.png"
    img = QImage(256, 256, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    renderer.render(p)
    p.end()
    img.save(str(png_path), "PNG")

    try:
        from PIL import Image

        pil_img = Image.open(png_path).convert("RGBA")
        pil_img.save(
            assets_dir / "icon.ico",
            format="ICO",
            sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )
    except Exception:
        pass
