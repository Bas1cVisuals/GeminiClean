"""Procedural SVG vector icons & AI Meta Chopper brand icon (crisp at 1x and high-DPI)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_PATHS = {
    "sparkle": '<path d="M12 2.5C12.9 7.8 16.2 11.1 21.5 12C16.2 12.9 12.9 16.2 12 21.5C11.1 16.2 7.8 12.9 2.5 12C7.8 11.1 11.1 7.8 12 2.5Z"/>',
    "chop": '<path d="M14.5 3 21 9.5l-9.2 9.2a2.2 2.2 0 0 1-3.1 0L5.3 15.3a2.2 2.2 0 0 1 0-3.1L14.5 3Z"/><path d="m11 6.5 6.5 6.5M3 21l4.2-4.2"/>',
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
    "heart": '<path d="M12 20.5s-7.5-4.7-9.2-9.2A5.3 5.3 0 0 1 12 6.2a5.3 5.3 0 0 1 9.2 5.1c-1.7 4.5-9.2 9.2-9.2 9.2Z"/>',
    "film": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 12h18"/>',
}


def make_svg_icon(name: str, color: str = "#CBD5E1", size: int = 18) -> QIcon:
    body = _PATHS.get(name, _PATHS["chop"])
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
      <stop offset="0%" stop-color="#171A26"/>
      <stop offset="100%" stop-color="#0B0D13"/>
    </linearGradient>
    <linearGradient id="acc" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#8A8EF7"/>
      <stop offset="50%" stop-color="#4FB3E0"/>
      <stop offset="100%" stop-color="#38D399"/>
    </linearGradient>
    <linearGradient id="blade" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#A7B6CC"/>
    </linearGradient>
  </defs>
  <rect x="10" y="10" width="236" height="236" rx="56" fill="url(#bg)" stroke="#2F3950" stroke-width="6"/>
  <path d="M128 42 C138 94 162 118 214 128 C162 138 138 162 128 214 C118 162 94 138 42 128 C94 118 118 94 128 42 Z" fill="url(#acc)" opacity="0.94"/>
  <!-- Diagonal clean slice ("chop") across sparkle -->
  <line x1="50" y1="206" x2="206" y2="50" stroke="#0B0D13" stroke-width="26" stroke-linecap="round"/>
  <line x1="54" y1="202" x2="202" y2="54" stroke="url(#blade)" stroke-width="11" stroke-linecap="round"/>
  <!-- Verified clean badge -->
  <circle cx="192" cy="192" r="28" fill="#102920" stroke="#38D399" stroke-width="6"/>
  <path d="M179 192 L188 201 L206 183" fill="none" stroke="#38D399" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>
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
