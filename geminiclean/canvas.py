"""Interactive Before/After split-slider canvas with detection overlay, zoom & manual brush mask."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QImage,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QWheelEvent,
)
from PySide6.QtWidgets import QWidget

from geminiclean.detector import DetectionResult


def _rgb_to_qimage(rgb: np.ndarray) -> QImage:
    h, w, ch = rgb.shape
    contig = np.ascontiguousarray(rgb)
    return QImage(contig.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()


class CompareCanvas(QWidget):
    files_dropped = Signal(list)
    mask_updated = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setMinimumSize(460, 360)

        self._before_px: Optional[QPixmap] = None
        self._after_px: Optional[QPixmap] = None
        self._img_size: tuple[int, int] = (0, 0)
        self._detection: Optional[DetectionResult] = None
        self._manual_mask: Optional[np.ndarray] = None  # uint8 [h, w] in 0..255

        self.view_mode: str = "split"  # "split" | "after" | "before"
        self.show_box: bool = True
        self.brush_enabled: bool = False
        self.brush_radius: int = 18
        self.split_ratio: float = 0.50
        self.zoom: float = 1.0

        self._dragging_split = False
        self._painting = False
        self._last_pt: Optional[tuple[int, int]] = None
        self._cursor_pos: Optional[QPointF] = None

    # ------------------------------------------------------------ data setters
    def set_images(
        self,
        before_rgb: np.ndarray,
        after_rgb: np.ndarray,
        detection: Optional[DetectionResult] = None,
        reset_mask: bool = False,
    ) -> None:
        h, w = before_rgb.shape[:2]
        self._img_size = (w, h)
        self._before_px = QPixmap.fromImage(_rgb_to_qimage(before_rgb))
        self._after_px = QPixmap.fromImage(_rgb_to_qimage(after_rgb))
        self._detection = detection
        if reset_mask or self._manual_mask is None or self._manual_mask.shape[:2] != (h, w):
            self._manual_mask = np.zeros((h, w), dtype=np.uint8)
        self.update()

    def set_after_only(self, after_rgb: np.ndarray, detection: Optional[DetectionResult] = None) -> None:
        self._after_px = QPixmap.fromImage(_rgb_to_qimage(after_rgb))
        if detection is not None:
            self._detection = detection
        self.update()

    def clear_images(self) -> None:
        self._before_px = None
        self._after_px = None
        self._detection = None
        self._manual_mask = None
        self._img_size = (0, 0)
        self.update()

    def clear_manual_mask(self) -> None:
        if self._manual_mask is not None:
            self._manual_mask.fill(0)
            self.mask_updated.emit()
            self.update()

    def manual_mask(self) -> Optional[np.ndarray]:
        return self._manual_mask

    def has_manual_mask(self) -> bool:
        return self._manual_mask is not None and int(self._manual_mask.sum()) > 0

    def set_zoom(self, z: float) -> None:
        self.zoom = float(np.clip(z, 0.5, 5.0))
        self.update()

    # ------------------------------------------------------------ geometry
    def _draw_rect(self) -> QRectF:
        w, h = self._img_size
        if w <= 0 or h <= 0:
            return QRectF()
        pad = 16.0
        avail_w = max(40.0, self.width() - pad * 2)
        avail_h = max(40.0, self.height() - pad * 2)
        fit_scale = min(avail_w / w, avail_h / h)
        scale = fit_scale * self.zoom
        dw, dh = w * scale, h * scale
        ox = (self.width() - dw) * 0.5
        oy = (self.height() - dh) * 0.5
        return QRectF(ox, oy, dw, dh)

    def _widget_to_image(self, pos: QPointF) -> Optional[tuple[int, int]]:
        rect = self._draw_rect()
        if rect.isEmpty() or self._img_size[0] <= 0:
            return None
        ix = int(round((pos.x() - rect.x()) / rect.width() * self._img_size[0]))
        iy = int(round((pos.y() - rect.y()) / rect.height() * self._img_size[1]))
        ix = max(0, min(self._img_size[0] - 1, ix))
        iy = max(0, min(self._img_size[1] - 1, iy))
        return ix, iy

    # ------------------------------------------------------------ events
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        paths: List[str] = []
        for url in event.mimeData().urls():
            if url.isLocalFile():
                paths.append(url.toLocalFile())
        if paths:
            self.files_dropped.emit(paths)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self._before_px is None:
            return
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 1 / 1.15
        self.set_zoom(self.zoom * factor)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self._before_px is None:
            return
        pos = event.position()
        if self.brush_enabled and self._manual_mask is not None:
            pt = self._widget_to_image(pos)
            if pt is not None:
                self._painting = True
                self._last_pt = pt
                cv2.circle(self._manual_mask, pt, self.brush_radius, 255, -1)
                self.update()
            return

        if self.view_mode == "split":
            rect = self._draw_rect()
            if not rect.isEmpty():
                self._dragging_split = True
                self.split_ratio = float(np.clip((pos.x() - rect.x()) / rect.width(), 0.02, 0.98))
                self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        self._cursor_pos = pos
        if self._painting and self._manual_mask is not None:
            pt = self._widget_to_image(pos)
            if pt is not None:
                if self._last_pt is not None:
                    cv2.line(self._manual_mask, self._last_pt, pt, 255, max(2, self.brush_radius * 2))
                cv2.circle(self._manual_mask, pt, self.brush_radius, 255, -1)
                self._last_pt = pt
                self.update()
            return

        if self._dragging_split:
            rect = self._draw_rect()
            if not rect.isEmpty():
                self.split_ratio = float(np.clip((pos.x() - rect.x()) / rect.width(), 0.02, 0.98))
                self.update()
        elif self.brush_enabled:
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._painting:
            self._painting = False
            self._last_pt = None
            self.mask_updated.emit()
        if self._dragging_split:
            self._dragging_split = False

    # ------------------------------------------------------------ paint
    def paintEvent(self, event) -> None:  # noqa: ANN001
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Calm obsidian canvas backdrop
        p.fillRect(self.rect(), QColor("#0B0D12"))
        p.setPen(QPen(QColor("#1E2430"), 1))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)

        if self._before_px is None or self._after_px is None:
            # Empty drop zone state
            cx, cy = self.width() / 2, self.height() / 2
            box = QRectF(cx - 190, cy - 92, 380, 184)
            pen = QPen(QColor("#2D364A"), 1.6, Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(QColor(22, 26, 36, 170))
            p.drawRoundedRect(box, 16, 16)

            f = QFont("Segoe UI", 13)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor("#E7ECF4"))
            p.drawText(QRectF(box.x(), box.y() + 56, box.width(), 28), Qt.AlignmentFlag.AlignCenter, "Drop Gemini / AI Images or Folder Here")

            f2 = QFont("Segoe UI", 10)
            p.setFont(f2)
            p.setPen(QColor("#8E98AC"))
            p.drawText(
                QRectF(box.x() + 18, box.y() + 92, box.width() - 36, 52),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                "AI Meta Chopper · Local sparkle removal & deep\nC2PA / JUMBF / XMP / EXIF / PNG metadata stripping",
            )
            p.end()
            return

        rect = self._draw_rect()
        # Subtle frame behind image
        p.fillRect(rect.adjusted(-1, -1, 1, 1), QColor("#252C3B"))

        if self.view_mode == "before":
            p.drawPixmap(rect, self._before_px, QRectF(self._before_px.rect()))
        elif self.view_mode == "after":
            p.drawPixmap(rect, self._after_px, QRectF(self._after_px.rect()))
        else:
            split_x = rect.x() + rect.width() * self.split_ratio
            # Left side = BEFORE (original)
            p.save()
            p.setClipRect(QRectF(rect.x(), rect.y(), split_x - rect.x(), rect.height()))
            p.drawPixmap(rect, self._before_px, QRectF(self._before_px.rect()))
            p.restore()
            # Right side = AFTER (cleaned)
            p.save()
            p.setClipRect(QRectF(split_x, rect.y(), rect.right() - split_x, rect.height()))
            p.drawPixmap(rect, self._after_px, QRectF(self._after_px.rect()))
            p.restore()

            # Divider handle
            p.setPen(QPen(QColor("#E7ECF4"), 2))
            p.drawLine(QPointF(split_x, rect.y()), QPointF(split_x, rect.bottom()))
            handle = QPointF(split_x, rect.center().y())
            p.setBrush(QColor("#141822"))
            p.setPen(QPen(QColor("#7C82F0"), 2))
            p.drawEllipse(handle, 14, 14)
            p.setPen(QPen(QColor("#F2F5FA"), 1.6))
            p.drawLine(QPointF(split_x - 5, handle.y()), QPointF(split_x - 2, handle.y() - 3))
            p.drawLine(QPointF(split_x - 5, handle.y()), QPointF(split_x - 2, handle.y() + 3))
            p.drawLine(QPointF(split_x + 5, handle.y()), QPointF(split_x + 2, handle.y() - 3))
            p.drawLine(QPointF(split_x + 5, handle.y()), QPointF(split_x + 2, handle.y() + 3))

            # Corner pills
            self._draw_pill(p, rect.x() + 10, rect.y() + 10, "BEFORE", QColor("#D9A34E"))
            self._draw_pill(p, rect.right() - 74, rect.y() + 10, "AFTER", QColor("#3FC08A"))

        # Manual brush mask overlay (translucent indigo highlight)
        if self._manual_mask is not None and self.brush_enabled and int(self._manual_mask.sum()) > 0:
            mh, mw = self._manual_mask.shape[:2]
            overlay = np.zeros((mh, mw, 4), dtype=np.uint8)
            sel = self._manual_mask > 0
            overlay[sel] = [124, 130, 240, 115]
            qov = QImage(overlay.data, mw, mh, 4 * mw, QImage.Format.Format_RGBA8888)
            p.drawImage(rect, qov)

        # Detection box overlay
        if self.show_box and self._detection is not None and self._img_size[0] > 0:
            d = self._detection
            sx = rect.width() / self._img_size[0]
            sy = rect.height() / self._img_size[1]
            dbox = QRectF(rect.x() + d.x * sx, rect.y() + d.y * sy, d.size * sx, d.size * sy)
            col = QColor("#3FC08A") if d.found else QColor("#6B7487")
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(col, 1.8, Qt.PenStyle.DashLine))
            p.drawRoundedRect(dbox, 4, 4)

        # Brush cursor ring
        if self.brush_enabled and self._cursor_pos is not None and rect.contains(self._cursor_pos):
            sr = self.brush_radius * (rect.width() / max(1, self._img_size[0]))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#B4B8FA"), 1.5))
            p.drawEllipse(self._cursor_pos, sr, sr)

        p.end()

    def _draw_pill(self, p: QPainter, x: float, y: float, text: str, dot_color: QColor) -> None:
        r = QRectF(x, y, 64, 22)
        p.setBrush(QColor(14, 16, 21, 200))
        p.setPen(QPen(QColor(255, 255, 255, 35), 1))
        p.drawRoundedRect(r, 11, 11)
        f = QFont("Segoe UI", 8)
        f.setBold(True)
        p.setFont(f)
        p.setPen(dot_color)
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)
