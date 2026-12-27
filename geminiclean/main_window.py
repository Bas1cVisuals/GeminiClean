"""AI Meta Chopper main studio window — prominent, settings-adaptive watermark & AI metadata cleaner."""

from __future__ import annotations

import os
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geminiclean import (
    APP_NAME,
    APP_SUBTITLE,
    APP_VERSION,
    SUPPORT_PATREON,
    SUPPORT_SPONSORS,
    SUPPORT_UPI_ID,
    SUPPORT_UPI_NAME,
)
from geminiclean.canvas import CompareCanvas
from geminiclean.detector import DetectionResult, detect_watermark
from geminiclean.icons import make_svg_icon
from geminiclean.metadata import MetadataReport, inspect_metadata, save_clean_image
from geminiclean.pipeline import (
    SUPPORTED_EXTENSIONS,
    LoadedImage,
    compose_pil,
    load_image,
    process_image_file,
    unique_output_path,
)
from geminiclean.remover import RemoveOptions, remove_watermark

MODE_TIPS = {
    "auto": (
        "Auto · Best Balance",
        "Calibrated Gemini alpha-inversion on translucent corner sparkles, plus automatic rim polish or Telea/NS fill fallback.",
    ),
    "alpha": (
        "Reverse Alpha · Zero Blur",
        "Solves I = α·L + (1−α)·O directly with the measured Gemini sparkle map. Ideal for pure translucent marks — tune Alpha Strength if edges look faint.",
    ),
    "hybrid": (
        "Hybrid · Alpha + Rim Polish",
        "Inverts the sparkle mathematically, then polishes JPEG ringing around the diamond transition rim. Best quality on compressed screenshots & wallpapers.",
    ),
    "inpaint": (
        "Smart Fill · Opaque / Colored Logos",
        "Uses feathered Telea + Navier-Stokes inpainting. Alpha Strength is paused; adjust Mask Padding and Inpaint Radius for smooth texture blending.",
    ),
}

CORNER_TIPS = {
    "auto": "Scans all 4 corners (Bottom-Right first) with canonical 48px/96px Gemini priors.",
    "bottom-right": "Fastest mode — locks search to Google Gemini's default bottom-right corner.",
    "bottom-left": "Locks search to bottom-left corner (useful for rotated/mirrored exports).",
    "top-right": "Locks search to top-right corner.",
    "top-left": "Locks search to top-left corner.",
}


class SupportDialog(QDialog):
    """Sleek royal-purple support popup matching the web coffee card (Patreon + UPI + QR page)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Support {APP_NAME}")
        self.setFixedWidth(404)
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2B2768, stop:0.62 #4A1F8C, stop:1 #6119A3);
                border: 1px solid rgba(255,255,255,0.16);
                border-radius: 16px;
            }
            QLabel { color: #F4F5FB; background: transparent; }
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 18)
        lay.setSpacing(12)

        top = QHBoxLayout()
        top.setSpacing(12)
        cup = QLabel("☕")
        cup.setStyleSheet("font-size: 32px;")
        top.addWidget(cup)
        tcol = QVBoxLayout()
        tcol.setSpacing(1)
        hdr = QLabel("Enjoying the tool?")
        hdr.setStyleSheet("font-size: 19px; font-weight: 800; color: #FFFFFF;")
        subh = QLabel("Help keep it free & open source")
        subh.setStyleSheet("font-size: 12.5px; color: #D4C8F2;")
        tcol.addWidget(hdr)
        tcol.addWidget(subh)
        top.addLayout(tcol, 1)
        lay.addLayout(top)

        body = QLabel(
            "This tool is 100% free. If it saved you time, consider buying me a coffee via "
            "<b>Patreon</b> or a quick <b>UPI</b> donation — it helps cover maintenance costs "
            "and the upcoming Video &amp; GIF build!"
        )
        body.setWordWrap(True)
        body.setStyleSheet("font-size: 13px; color: #EAE4F8; line-height: 1.45;")
        lay.addWidget(body)

        btn_p = QPushButton("♥  Support on Patreon")
        btn_p.setMinimumHeight(44)
        btn_p.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_p.setStyleSheet("""
            QPushButton {
                background-color: #FF5A5F; color: #FFFFFF; border: none;
                border-radius: 12px; font-size: 14.5px; font-weight: 800;
            }
            QPushButton:hover { background-color: #FF7075; }
        """)
        btn_p.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SUPPORT_PATREON)))
        lay.addWidget(btn_p)

        upi_id = SUPPORT_UPI_ID.strip()
        btn_u = QPushButton("⚡  Donate via UPI (India)")
        btn_u.setMinimumHeight(44)
        btn_u.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_u.setStyleSheet("""
            QPushButton {
                background-color: #0E9F57; color: #FFFFFF; border: none;
                border-radius: 12px; font-size: 14.5px; font-weight: 800;
            }
            QPushButton:hover { background-color: #12B564; }
        """)
        btn_u.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://bas1cvisuals.github.io/GeminiClean/donate.html")))
        lay.addWidget(btn_u)

        if upi_id:
            pill = QFrame()
            pill.setStyleSheet("QFrame { background: rgba(14,16,24,0.42); border: 1px solid rgba(255,255,255,0.18); border-radius: 10px; }")
            pl = QHBoxLayout(pill)
            pl.setContentsMargins(11, 7, 8, 7)
            pl.setSpacing(8)
            id_lbl = QLabel(f"UPI: <b>{upi_id}</b>")
            id_lbl.setStyleSheet("font-size: 12px; color: #D7FBE8;")
            id_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            pl.addWidget(id_lbl, 1)
            params = urllib.parse.urlencode({"pa": upi_id, "pn": SUPPORT_UPI_NAME, "cu": "INR"})
            btn_app = QPushButton("App")
            btn_app.setStyleSheet("QPushButton { background: rgba(14,159,87,0.38); border: 1px solid rgba(110,231,183,0.45); border-radius: 7px; padding: 4px 10px; color: #FFFFFF; font-size: 11.5px; font-weight: 700; }")
            btn_app.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(f"upi://pay?{params}")))
            btn_copy = QPushButton("Copy")
            btn_copy.setStyleSheet("QPushButton { background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.22); border-radius: 7px; padding: 4px 10px; color: #FFFFFF; font-size: 11.5px; font-weight: 700; }")
            btn_copy.clicked.connect(lambda: self._copy_upi(upi_id, btn_copy))
            pl.addWidget(btn_app)
            pl.addWidget(btn_copy)
            lay.addWidget(pill)

        foot_row = QHBoxLayout()
        btn_gh = QPushButton("GitHub Sponsors")
        btn_gh.setStyleSheet("QPushButton { background: transparent; border: none; color: #D6CCF5; font-size: 12px; font-weight: 600; } QPushButton:hover { color: #FFFFFF; }")
        btn_gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SUPPORT_SPONSORS)))
        btn_no = QPushButton("No thanks")
        btn_no.setStyleSheet("QPushButton { background: transparent; border: none; color: #B8A5DF; font-size: 12.5px; font-weight: 600; } QPushButton:hover { color: #FFFFFF; }")
        btn_no.clicked.connect(self.accept)
        foot_row.addWidget(btn_gh)
        foot_row.addStretch()
        foot_row.addWidget(btn_no)
        lay.addLayout(foot_row)

    @staticmethod
    def _copy_upi(upi_id: str, btn: QPushButton) -> None:
        QApplication.clipboard().setText(upi_id)
        btn.setText("Copied!")
        QTimer.singleShot(1800, lambda: btn.setText("Copy"))


class BatchWorker(QThread):
    progress = Signal(int, int, str)
    item_done = Signal(str, str, int, int, str)
    item_error = Signal(str, str)
    finished_all = Signal(int, int)

    def __init__(
        self,
        paths: List[Path],
        out_dir: Path,
        options: RemoveOptions,
        strip_metadata: bool,
        keep_icc: bool,
        suffix: str,
        out_fmt: str,
        quality: int,
    ) -> None:
        super().__init__()
        self.paths = paths
        self.out_dir = out_dir
        self.options = options
        self.strip_metadata = strip_metadata
        self.keep_icc = keep_icc
        self.suffix = suffix
        self.out_fmt = out_fmt
        self.quality = quality

    def run(self) -> None:
        ok_count = 0
        err_count = 0
        total = len(self.paths)
        for idx, p in enumerate(self.paths, start=1):
            self.progress.emit(idx - 1, total, p.name)
            try:
                res = process_image_file(
                    p,
                    self.out_dir,
                    options=self.options,
                    strip_metadata=self.strip_metadata,
                    keep_icc=self.keep_icc,
                    suffix=self.suffix,
                    output_format=self.out_fmt,
                    jpeg_quality=self.quality,
                )
                self.item_done.emit(
                    str(p),
                    str(res.output_path),
                    res.before_meta.ai_flags_count,
                    res.after_meta.ai_flags_count,
                    res.remove_result.method_used,
                )
                ok_count += 1
            except Exception as exc:
                self.item_error.emit(str(p), str(exc))
                err_count += 1
        self.progress.emit(total, total, "Done")
        self.finished_all.emit(ok_count, err_count)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} — {APP_SUBTITLE}")
        self.resize(1360, 840)
        self.setMinimumSize(1060, 700)
        self.setAcceptDrops(True)

        self._paths: List[Path] = []
        self._current: Optional[LoadedImage] = None
        self._cached_det: Optional[DetectionResult] = None
        self._det_key: Optional[tuple[str, str, int]] = None
        self._last_output_rgb = None
        self._last_method: str = "skipped"
        self._after_meta: Optional[MetadataReport] = None
        self._batch_worker: Optional[BatchWorker] = None
        self._item_status: Dict[str, str] = {}

        self._output_dir = Path.home() / "Pictures" / APP_NAME

        self._live_timer = QTimer(self)
        self._live_timer.setSingleShot(True)
        self._live_timer.setInterval(95)
        self._live_timer.timeout.connect(self._recompute_preview)

        self._build_ui()
        self._sync_adaptive_ui()

    # ------------------------------------------------------------ UI layout
    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        # ---- Top Header Bar
        topbar = QFrame()
        topbar.setObjectName("topbar")
        tb = QHBoxLayout(topbar)
        tb.setContentsMargins(14, 9, 14, 9)
        tb.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setPixmap(make_svg_icon("chop", "#8C92F6", 22).pixmap(22, 22))
        tb.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        trow = QHBoxLayout()
        trow.setSpacing(8)
        t = QLabel(APP_NAME)
        t.setObjectName("title")
        ver = QLabel(f"v{APP_VERSION}")
        ver.setObjectName("badgeVer")
        roadmap = QLabel("Next: Video & GIF")
        roadmap.setObjectName("badgeInfo")
        trow.addWidget(t)
        trow.addWidget(ver)
        trow.addWidget(roadmap)
        trow.addStretch()
        title_col.addLayout(trow)
        sub = QLabel("Calibrated Gemini sparkle remover & deep AI metadata chopper (C2PA · JUMBF · XMP · EXIF · PNG)")
        sub.setObjectName("muted")
        title_col.addWidget(sub)
        tb.addLayout(title_col)

        tb.addStretch()

        self.badge_privacy = QLabel("100% Offline · Zero Uploads")
        self.badge_privacy.setObjectName("badgeClean")
        tb.addWidget(self.badge_privacy)

        btn_sup = QPushButton(" Support / UPI")
        btn_sup.setObjectName("supportBtn")
        btn_sup.setIcon(make_svg_icon("heart", "#F0A6CB", 14))
        btn_sup.clicked.connect(self._open_support)
        tb.addWidget(btn_sup)

        outer.addWidget(topbar)

        # ---- Main 3-Column Workspace
        body = QHBoxLayout()
        body.setSpacing(10)

        body.addWidget(self._build_left_queue(), 0)
        body.addWidget(self._build_center_canvas(), 1)
        body.addWidget(self._build_right_sidebar(), 0)

        outer.addLayout(body, 1)

        # ---- Bottom Status / Batch Progress Bar
        sbar = QFrame()
        sbar.setObjectName("statusbar")
        sl = QHBoxLayout(sbar)
        sl.setContentsMargins(12, 7, 12, 7)
        sl.setSpacing(10)

        self.lbl_status = QLabel("Ready — drop any Gemini or AI image or folder to inspect watermark & metadata.")
        self.lbl_status.setObjectName("muted")
        sl.addWidget(self.lbl_status, 1)

        self.badge_det = QLabel("No image")
        self.badge_det.setObjectName("badgeNeutral")
        sl.addWidget(self.badge_det)

        self.badge_meta = QLabel("Metadata: —")
        self.badge_meta.setObjectName("badgeNeutral")
        sl.addWidget(self.badge_meta)

        self.progress = QProgressBar()
        self.progress.setFixedWidth(140)
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        sl.addWidget(self.progress)

        outer.addWidget(sbar)

    def _build_left_queue(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(252)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        hdr = QHBoxLayout()
        eb = QLabel("IMAGE QUEUE")
        eb.setObjectName("eyebrow")
        self.lbl_qcount = QLabel("0")
        self.lbl_qcount.setObjectName("badgeNeutral")
        hdr.addWidget(eb)
        hdr.addStretch()
        hdr.addWidget(self.lbl_qcount)
        lay.addLayout(hdr)

        btns = QHBoxLayout()
        btns.setSpacing(6)
        b_add = QPushButton(" Add")
        b_add.setIcon(make_svg_icon("plus", "#CBD5E1", 15))
        b_add.clicked.connect(self._choose_files)
        b_dir = QPushButton(" Folder")
        b_dir.setIcon(make_svg_icon("folder", "#CBD5E1", 15))
        b_dir.clicked.connect(self._choose_folder)
        b_clr = QPushButton()
        b_clr.setIcon(make_svg_icon("trash", "#9AA4B7", 15))
        b_clr.setFixedWidth(34)
        b_clr.setToolTip("Clear queue")
        b_clr.clicked.connect(self._clear_queue)
        btns.addWidget(b_add, 1)
        btns.addWidget(b_dir, 1)
        btns.addWidget(b_clr)
        lay.addLayout(btns)

        self.queue_list = QListWidget()
        self.queue_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.queue_list.currentRowChanged.connect(self._on_select_row)
        lay.addWidget(self.queue_list, 1)

        # Next Build Roadmap Card
        rm = QFrame()
        rm.setObjectName("roadmapCard")
        rml = QVBoxLayout(rm)
        rml.setContentsMargins(9, 8, 9, 8)
        rml.setSpacing(3)
        rh = QHBoxLayout()
        ri = QLabel()
        ri.setPixmap(make_svg_icon("film", "#82CCF0", 14).pixmap(14, 14))
        rt = QLabel("NEXT BUILD · v0.3")
        rt.setStyleSheet("font-size:10px; font-weight:700; color:#82CCF0; letter-spacing:0.6px;")
        rh.addWidget(ri)
        rh.addWidget(rt)
        rh.addStretch()
        rml.addLayout(rh)
        rb = QLabel("Video & GIF Chopper — MP4, WEBM, MOV & GIF frame-by-frame watermark & metadata cleaning.")
        rb.setWordWrap(True)
        rb.setStyleSheet("font-size:11px; color:#A8B6CC;")
        rml.addWidget(rb)
        lay.addWidget(rm)

        out_card = QFrame()
        out_card.setObjectName("card")
        ol = QVBoxLayout(out_card)
        ol.setContentsMargins(9, 8, 9, 8)
        ol.setSpacing(5)
        ol_eb = QLabel("OUTPUT FOLDER")
        ol_eb.setObjectName("eyebrow")
        ol.addWidget(ol_eb)
        self.txt_outdir = QLineEdit(str(self._output_dir))
        self.txt_outdir.setReadOnly(True)
        ol.addWidget(self.txt_outdir)
        ob = QHBoxLayout()
        ob.setSpacing(5)
        b_chg = QPushButton("Change")
        b_chg.clicked.connect(self._choose_output_dir)
        b_opn = QPushButton("Open")
        b_opn.clicked.connect(self._open_output_dir)
        ob.addWidget(b_chg, 1)
        ob.addWidget(b_opn, 1)
        ol.addLayout(ob)
        lay.addWidget(out_card)

        return panel

    def _build_center_canvas(self) -> QWidget:
        wrap = QWidget()
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        # Toolbar
        bar = QFrame()
        bar.setObjectName("panel")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(10, 6, 10, 6)
        bl.setSpacing(6)

        self.btn_split = QPushButton(" Split")
        self.btn_split.setIcon(make_svg_icon("split", "#CBD5E1", 15))
        self.btn_split.setCheckable(True)
        self.btn_split.setChecked(True)
        self.btn_split.clicked.connect(lambda: self._set_view_mode("split"))

        self.btn_after = QPushButton(" Clean")
        self.btn_after.setIcon(make_svg_icon("check", "#6CE0B0", 15))
        self.btn_after.setCheckable(True)
        self.btn_after.clicked.connect(lambda: self._set_view_mode("after"))

        self.btn_before = QPushButton(" Original")
        self.btn_before.setIcon(make_svg_icon("eye", "#D9A34E", 15))
        self.btn_before.setCheckable(True)
        self.btn_before.clicked.connect(lambda: self._set_view_mode("before"))

        bl.addWidget(self.btn_split)
        bl.addWidget(self.btn_after)
        bl.addWidget(self.btn_before)
        bl.addStretch()

        self.btn_box = QPushButton(" Box")
        self.btn_box.setIcon(make_svg_icon("box", "#6CE0B0", 15))
        self.btn_box.setCheckable(True)
        self.btn_box.setChecked(True)
        self.btn_box.toggled.connect(self._toggle_box)
        bl.addWidget(self.btn_box)

        self.btn_brush = QPushButton(" Brush Mask")
        self.btn_brush.setIcon(make_svg_icon("brush", "#B4B8FA", 15))
        self.btn_brush.setCheckable(True)
        self.btn_brush.toggled.connect(self._toggle_brush)
        bl.addWidget(self.btn_brush)

        self.btn_clr_mask = QPushButton("Clear Mask")
        self.btn_clr_mask.clicked.connect(lambda: self.canvas.clear_manual_mask())
        bl.addWidget(self.btn_clr_mask)

        b_fit = QPushButton("Fit")
        b_fit.setFixedWidth(44)
        b_fit.clicked.connect(lambda: self.canvas.set_zoom(1.0))
        b_z2 = QPushButton("2×")
        b_z2.setFixedWidth(40)
        b_z2.clicked.connect(lambda: self.canvas.set_zoom(2.0))
        bl.addWidget(b_fit)
        bl.addWidget(b_z2)

        lay.addWidget(bar)

        # Prominent live AI Risk / Detection Confidence Strip
        risk_bar = QFrame()
        risk_bar.setObjectName("card")
        rl = QHBoxLayout(risk_bar)
        rl.setContentsMargins(11, 6, 11, 6)
        rl.setSpacing(8)

        self.pill_c2pa = QLabel("C2PA: —")
        self.pill_c2pa.setObjectName("badgeNeutral")
        self.pill_xmp = QLabel("XMP: —")
        self.pill_xmp.setObjectName("badgeNeutral")
        self.pill_exif = QLabel("EXIF: —")
        self.pill_exif.setObjectName("badgeNeutral")
        self.pill_chunks = QLabel("PNG/Other: —")
        self.pill_chunks.setObjectName("badgeNeutral")

        rl.addWidget(self.pill_c2pa)
        rl.addWidget(self.pill_xmp)
        rl.addWidget(self.pill_exif)
        rl.addWidget(self.pill_chunks)
        rl.addStretch()

        conf_lbl = QLabel("Sparkle Confidence")
        conf_lbl.setStyleSheet("font-size:11px; color:#9AA4B7; font-weight:600;")
        self.conf_bar = QProgressBar()
        self.conf_bar.setRange(0, 100)
        self.conf_bar.setValue(0)
        self.conf_bar.setTextVisible(False)
        self.conf_bar.setFixedWidth(96)
        self.conf_bar.setFixedHeight(8)
        self.lbl_conf = QLabel("0%")
        self.lbl_conf.setStyleSheet("font-size:11.5px; font-weight:700; color:#8C92F6;")
        rl.addWidget(conf_lbl)
        rl.addWidget(self.conf_bar)
        rl.addWidget(self.lbl_conf)

        lay.addWidget(risk_bar)

        # Adaptive brush cue (only shown when Brush Mask is active)
        self.brush_banner = QFrame()
        self.brush_banner.setObjectName("modeTip")
        bbl = QHBoxLayout(self.brush_banner)
        bbl.setContentsMargins(10, 5, 10, 5)
        bt = QLabel("Brush Mask active — drag on the image to paint extra logos/text to erase. Turn off Brush Mask to drag the Split slider.")
        bt.setStyleSheet("font-size:11.5px; color:#C7CBFD; font-weight:600;")
        bbl.addWidget(bt)
        self.brush_banner.setVisible(False)
        lay.addWidget(self.brush_banner)

        self.canvas = CompareCanvas()
        self.canvas.files_dropped.connect(self.add_paths)
        self.canvas.mask_updated.connect(self._schedule_live_update)
        lay.addWidget(self.canvas, 1)

        return wrap

    def _build_right_sidebar(self) -> QTabWidget:
        tabs = QTabWidget()
        tabs.setFixedWidth(382)

        # ---- Tab 1: Adaptive Cleaner Controls (scrollable body + pinned action footer)
        tab_wrap = QWidget()
        tw_lay = QVBoxLayout(tab_wrap)
        tw_lay.setContentsMargins(0, 0, 0, 0)
        tw_lay.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")

        t_clean = QWidget()
        cl = QVBoxLayout(t_clean)
        cl.setContentsMargins(12, 9, 14, 8)
        cl.setSpacing(5)

        mode_lbl = QLabel("REMOVAL ENGINE")
        mode_lbl.setObjectName("eyebrow")
        cl.addWidget(mode_lbl)
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem("Auto (Best: Hybrid / Alpha / Fill)", "auto")
        self.cmb_mode.addItem("Reverse Alpha-Blending (Zero Blur)", "alpha")
        self.cmb_mode.addItem("Hybrid (Reverse Alpha + Rim Polish)", "hybrid")
        self.cmb_mode.addItem("Smart Fill (Opaque / Colored Logo)", "inpaint")
        self.cmb_mode.currentIndexChanged.connect(self._on_mode_changed)
        cl.addWidget(self.cmb_mode)

        # Adaptive Live Mode Explanation Card
        self.mode_tip_card = QFrame()
        self.mode_tip_card.setObjectName("modeTip")
        mt = QVBoxLayout(self.mode_tip_card)
        mt.setContentsMargins(9, 7, 9, 7)
        mt.setSpacing(2)
        self.lbl_mode_title = QLabel()
        self.lbl_mode_title.setStyleSheet("font-size:11.5px; font-weight:700; color:#C7CBFD;")
        self.lbl_mode_desc = QLabel()
        self.lbl_mode_desc.setWordWrap(True)
        self.lbl_mode_desc.setStyleSheet("font-size:11px; color:#A8B4CA;")
        mt.addWidget(self.lbl_mode_title)
        mt.addWidget(self.lbl_mode_desc)
        cl.addWidget(self.mode_tip_card)

        c_lbl = QLabel("CORNER SEARCH")
        c_lbl.setObjectName("eyebrow")
        cl.addWidget(c_lbl)
        self.cmb_corner = QComboBox()
        self.cmb_corner.addItem("Auto (All 4 corners, Bottom-Right first)", "auto")
        self.cmb_corner.addItem("Bottom-Right (Gemini Default)", "bottom-right")
        self.cmb_corner.addItem("Bottom-Left", "bottom-left")
        self.cmb_corner.addItem("Top-Right", "top-right")
        self.cmb_corner.addItem("Top-Left", "top-left")
        self.cmb_corner.currentIndexChanged.connect(self._on_detect_param_changed)
        cl.addWidget(self.cmb_corner)

        self.lbl_corner_tip = QLabel()
        self.lbl_corner_tip.setWordWrap(True)
        self.lbl_corner_tip.setStyleSheet("font-size:10.5px; color:#8E98AC;")
        cl.addWidget(self.lbl_corner_tip)

        # Dynamic Adaptive Sliders
        self.sld_sens, self.lbl_sens, self.lbl_sens_name = self._add_slider(
            cl, "Detection Sensitivity", 0, 100, 55, "%", self._on_detect_param_changed
        )
        self.sld_alpha, self.lbl_alpha, self.lbl_alpha_name = self._add_slider(
            cl, "Alpha Strength", 40, 160, 100, "%", self._schedule_live_update
        )
        self.sld_pad, self.lbl_pad, self.lbl_pad_name = self._add_slider(
            cl, "Mask Edge Padding", 0, 10, 2, " px", self._schedule_live_update
        )
        self.sld_rad, self.lbl_rad, self.lbl_rad_name = self._add_slider(
            cl, "Inpaint Radius", 2, 14, 4, " px", self._schedule_live_update
        )
        self.sld_brush, self.lbl_brush, self.lbl_brush_name = self._add_slider(
            cl, "Manual Brush Size", 4, 60, 18, " px", self._on_brush_size
        )

        self.chk_force = QCheckBox("Force remove at canonical corner if missed")
        self.chk_force.toggled.connect(self._schedule_live_update)
        cl.addWidget(self.chk_force)

        # Metadata Cleaning Scope
        meta_eb = QLabel("METADATA CLEANING SCOPE")
        meta_eb.setObjectName("eyebrow")
        cl.addWidget(meta_eb)

        self.chk_strip = QCheckBox("Always strip C2PA · XMP · EXIF · IPTC · PNG")
        self.chk_strip.setChecked(True)
        self.chk_strip.setEnabled(False)
        self.chk_strip.setToolTip("Outputs are always rebuilt from raw pixels to guarantee zero AI metadata leaks.")
        cl.addWidget(self.chk_strip)

        self.chk_icc = QCheckBox("Keep ICC color profile (accurate colors)")
        self.chk_icc.setChecked(True)
        cl.addWidget(self.chk_icc)

        # Export Settings
        out_eb = QLabel("EXPORT SETTINGS")
        out_eb.setObjectName("eyebrow")
        cl.addWidget(out_eb)

        fmt_row = QHBoxLayout()
        fmt_row.setSpacing(6)
        self.cmb_fmt = QComboBox()
        self.cmb_fmt.addItem("Same Format", "")
        self.cmb_fmt.addItem("PNG (Lossless)", "png")
        self.cmb_fmt.addItem("JPEG (High Quality)", "jpg")
        self.cmb_fmt.addItem("WEBP", "webp")
        self.cmb_fmt.addItem("AVIF (Modern)", "avif")
        self.cmb_fmt.currentIndexChanged.connect(self._sync_adaptive_ui)
        self.txt_suffix = QLineEdit("_chopped")
        self.txt_suffix.setPlaceholderText("_chopped")
        self.txt_suffix.setFixedWidth(98)
        self.txt_suffix.setTextMargins(2, 0, 2, 0)
        self.txt_suffix.textChanged.connect(self._update_filename_preview)
        fmt_row.addWidget(self.cmb_fmt, 1)
        fmt_row.addWidget(self.txt_suffix)
        cl.addLayout(fmt_row)

        self.sld_qual, self.lbl_qual, self.lbl_qual_name = self._add_slider(
            cl, "JPEG / WEBP Quality", 75, 100, 95, "", lambda: None
        )
        self.lbl_fmt_note = QLabel("Output preview: —")
        self.lbl_fmt_note.setStyleSheet("font-size:11px; color:#82CCF0;")
        self.lbl_fmt_note.setWordWrap(True)
        cl.addWidget(self.lbl_fmt_note)

        cl.addStretch()
        scroll.setWidget(t_clean)
        tw_lay.addWidget(scroll, 1)

        # Pinned action buttons (always visible, never clipped)
        act_foot = QFrame()
        act_foot.setStyleSheet("QFrame { border-top: 1px solid #202633; background: #13161D; border-bottom-left-radius: 10px; border-bottom-right-radius: 10px; }")
        af = QVBoxLayout(act_foot)
        af.setContentsMargins(12, 9, 12, 10)
        af.setSpacing(6)

        self.btn_save = QPushButton("  Chop && Save Image")
        self.btn_save.setObjectName("primary")
        self.btn_save.setIcon(make_svg_icon("save", "#FFFFFF", 16))
        self.btn_save.setMinimumHeight(36)
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save_current)
        af.addWidget(self.btn_save)

        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.btn_batch = QPushButton(" Batch Chop All")
        self.btn_batch.setObjectName("successBtn")
        self.btn_batch.setIcon(make_svg_icon("batch", "#7CE6BA", 15))
        self.btn_batch.setMinimumHeight(34)
        self.btn_batch.setEnabled(False)
        self.btn_batch.clicked.connect(self._run_batch)
        b_reset = QPushButton(" Reset")
        b_reset.setIcon(make_svg_icon("reset", "#9AA4B7", 14))
        b_reset.setMinimumHeight(34)
        b_reset.clicked.connect(self._reset_controls)
        row2.addWidget(self.btn_batch, 1)
        row2.addWidget(b_reset)
        af.addLayout(row2)
        tw_lay.addWidget(act_foot)

        tabs.addTab(tab_wrap, make_svg_icon("sliders", "#CBD5E1", 15), "Chopper")

        # ---- Tab 2: AI Metadata Inspector & Audit
        t_meta = QWidget()
        ml = QVBoxLayout(t_meta)
        ml.setContentsMargins(10, 10, 10, 10)
        ml.setSpacing(8)

        self.lbl_meta_head = QLabel("Load an image to audit C2PA, JUMBF, XMP, EXIF & PNG AI chunks.")
        self.lbl_meta_head.setWordWrap(True)
        self.lbl_meta_head.setObjectName("muted")
        ml.addWidget(self.lbl_meta_head)

        self.meta_table = QTableWidget(0, 3)
        self.meta_table.setHorizontalHeaderLabels(["Type", "Key", "Value"])
        self.meta_table.setAlternatingRowColors(True)
        self.meta_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.meta_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.meta_table.verticalHeader().setVisible(False)
        hh = self.meta_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        ml.addWidget(self.meta_table, 1)

        note = QFrame()
        note.setObjectName("card")
        nl = QVBoxLayout(note)
        nl.setContentsMargins(9, 8, 9, 8)
        nt = QLabel(
            "Saved files are reconstructed from raw pixels only — stripping C2PA/JUMBF, XMP, EXIF, IPTC, comments, and PNG text chunks.\n\n"
            "Honesty note: Visible corner Gemini logos and file metadata are fully removed. Invisible pixel-level SynthID watermarks cannot be guaranteed removed without re-synthesizing the image."
        )
        nt.setWordWrap(True)
        nt.setObjectName("muted")
        nl.addWidget(nt)
        ml.addWidget(note)

        tabs.addTab(t_meta, make_svg_icon("shield", "#6CE0B0", 15), "AI Metadata")
        return tabs

    def _add_slider(
        self,
        parent_layout: QVBoxLayout,
        label: str,
        min_v: int,
        max_v: int,
        val: int,
        unit: str,
        on_change,
    ):
        row = QHBoxLayout()
        l1 = QLabel(label)
        l1.setStyleSheet("font-size:12px; color:#C4CCE0;")
        lv = QLabel(f"{val}{unit}")
        lv.setStyleSheet("font-size:11.5px; color:#8C92F6; font-weight:700;")
        row.addWidget(l1)
        row.addStretch()
        row.addWidget(lv)
        parent_layout.addLayout(row)

        sld = QSlider(Qt.Orientation.Horizontal)
        sld.setRange(min_v, max_v)
        sld.setValue(val)
        sld.valueChanged.connect(lambda v, lab=lv, u=unit: lab.setText(f"{v}{u}"))
        sld.valueChanged.connect(lambda _: on_change())
        parent_layout.addWidget(sld)
        return sld, lv, l1

    # ------------------------------------------------------------ adaptive UI
    def _effective_ext(self) -> str:
        sel = self.cmb_fmt.currentData()
        if sel:
            return sel
        if self._current is not None:
            e = self._current.path.suffix.lstrip(".").lower()
            if e == "jpeg":
                return "jpg"
            return e or "png"
        return "png"

    def _sync_adaptive_ui(self) -> None:
        mode = self.cmb_mode.currentData() or "auto"
        corner = self.cmb_corner.currentData() or "auto"
        title, desc = MODE_TIPS.get(mode, MODE_TIPS["auto"])
        self.lbl_mode_title.setText(title)
        self.lbl_mode_desc.setText(desc)
        self.lbl_corner_tip.setText(CORNER_TIPS.get(corner, ""))

        # Adaptive slider availability by Removal Engine
        alpha_on = mode in ("auto", "alpha", "hybrid")
        pad_on = mode in ("auto", "hybrid", "inpaint") or self.btn_brush.isChecked()
        rad_on = mode in ("auto", "hybrid", "inpaint") or self.btn_brush.isChecked()

        for sld, val_lbl, name_lbl, enabled, hint in (
            (self.sld_alpha, self.lbl_alpha, self.lbl_alpha_name, alpha_on, "Alpha Strength" if alpha_on else "Alpha Strength (unused in Smart Fill)"),
            (self.sld_pad, self.lbl_pad, self.lbl_pad_name, pad_on, "Mask Edge Padding" if pad_on else "Mask Edge Padding (optional)"),
            (self.sld_rad, self.lbl_rad, self.lbl_rad_name, rad_on, "Inpaint Radius" if rad_on else "Inpaint Radius (unused in Alpha)"),
        ):
            sld.setEnabled(enabled)
            val_lbl.setEnabled(enabled)
            name_lbl.setEnabled(enabled)
            name_lbl.setText(hint)

        # Adaptive Brush controls
        brush_on = self.btn_brush.isChecked()
        self.sld_brush.setEnabled(brush_on)
        self.lbl_brush.setEnabled(brush_on)
        self.lbl_brush_name.setEnabled(brush_on)
        self.lbl_brush_name.setText("Manual Brush Size" if brush_on else "Manual Brush Size (enable Brush)")
        self.brush_banner.setVisible(brush_on)

        # Adaptive Quality slider based on Export Format
        ext = self._effective_ext()
        lossy = ext in ("jpg", "jpeg", "jfif", "webp", "avif")
        self.sld_qual.setEnabled(lossy)
        self.lbl_qual.setEnabled(lossy)
        self.lbl_qual_name.setEnabled(lossy)
        self.lbl_qual_name.setText("JPEG / WEBP / AVIF Quality" if lossy else "Quality (lossless format)")

        # ICC checkbox depends on strip metadata
        self.chk_icc.setEnabled(self.chk_strip.isChecked())
        self._update_filename_preview()

    def _update_filename_preview(self) -> None:
        ext = self._effective_ext()
        suffix = self.txt_suffix.text().strip() or "_chopped"
        if self._current is not None:
            stem = self._current.path.stem
            mode_tag = "lossless" if ext in ("png", "bmp", "tif", "tiff") else f"q{self.sld_qual.value()}"
            strip_tag = "0 AI tags" if self.chk_strip.isChecked() else "metadata kept"
            self.lbl_fmt_note.setText(f"Output: {stem}{suffix}.{ext} ({mode_tag} · {strip_tag})")
        else:
            self.lbl_fmt_note.setText(f"Output pattern: <name>{suffix}.{ext}")

    def _open_support(self) -> None:
        SupportDialog(self).exec()

    # ------------------------------------------------------------ drag & drop / queue
    def dragEnterEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: ANN001
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.add_paths(paths)

    def _choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Images",
            str(Path.home() / "Pictures"),
            "Images (*.png *.jpg *.jpeg *.jfif *.webp *.avif *.bmp *.tif *.tiff *.ico *.gif *.heic *.heif)",
        )
        if files:
            self.add_paths(files)

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Image Folder", str(Path.home() / "Pictures"))
        if folder:
            self.add_paths([folder])

    def _choose_output_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder", str(self._output_dir))
        if folder:
            self._output_dir = Path(folder)
            self.txt_outdir.setText(str(self._output_dir))

    def _open_output_dir(self) -> None:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(self._output_dir))  # type: ignore[attr-defined]
        except Exception:
            pass

    def _clear_queue(self) -> None:
        self._paths.clear()
        self._item_status.clear()
        self.queue_list.clear()
        self._current = None
        self._cached_det = None
        self._det_key = None
        self.canvas.clear_images()
        self.meta_table.setRowCount(0)
        self.lbl_meta_head.setText("Load an image to audit C2PA, JUMBF, XMP, EXIF & PNG AI chunks.")
        self.lbl_qcount.setText("0")
        self.badge_det.setText("No image")
        self.badge_det.setObjectName("badgeNeutral")
        self.badge_meta.setText("Metadata: —")
        self.badge_meta.setObjectName("badgeNeutral")
        for pill, txt in (
            (self.pill_c2pa, "C2PA: —"),
            (self.pill_xmp, "XMP: —"),
            (self.pill_exif, "EXIF: —"),
            (self.pill_chunks, "PNG/Other: —"),
        ):
            pill.setText(txt)
            pill.setObjectName("badgeNeutral")
        self.conf_bar.setValue(0)
        self.lbl_conf.setText("0%")
        self._refresh_badges()
        self._update_filename_preview()
        self.btn_save.setEnabled(False)
        self.btn_batch.setEnabled(False)

    def add_paths(self, raw_paths: List[str]) -> None:
        added = 0
        existing = {str(p.resolve()) for p in self._paths}
        for rp in raw_paths:
            p = Path(rp)
            targets: List[Path] = []
            if p.is_dir():
                for child in sorted(p.iterdir()):
                    if child.is_file() and child.suffix.lower() in SUPPORTED_EXTENSIONS:
                        targets.append(child)
            elif p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS:
                targets.append(p)
            for t in targets:
                key = str(t.resolve())
                if key in existing:
                    continue
                existing.add(key)
                self._paths.append(t)
                item = QListWidgetItem(t.name)
                item.setToolTip(str(t))
                self.queue_list.addItem(item)
                added += 1

        self.lbl_qcount.setText(str(len(self._paths)))
        self.btn_batch.setEnabled(bool(self._paths))
        if added > 0:
            self.lbl_status.setText(f"Added {added} image(s) to queue.")
            if self.queue_list.currentRow() < 0:
                self.queue_list.setCurrentRow(0)

    def _on_select_row(self, row: int) -> None:
        if row < 0 or row >= len(self._paths):
            return
        self.load_path(self._paths[row])

    def load_path(self, path: Path) -> None:
        try:
            loaded = load_image(path)
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, f"Failed to open image:\n{exc}")
            return
        self._current = loaded
        self._det_key = None
        self._cached_det = None
        self._populate_metadata_table(loaded.metadata)
        self._update_risk_pills(loaded.metadata)
        self._sync_adaptive_ui()
        self.btn_save.setEnabled(True)
        self._recompute_preview(reset_mask=True)

    # ------------------------------------------------------------ view & live controls
    def _set_view_mode(self, mode: str) -> None:
        self.btn_split.setChecked(mode == "split")
        self.btn_after.setChecked(mode == "after")
        self.btn_before.setChecked(mode == "before")
        self.canvas.view_mode = mode
        self.canvas.update()

    def _toggle_box(self, checked: bool) -> None:
        self.canvas.show_box = checked
        self.canvas.update()

    def _toggle_brush(self, checked: bool) -> None:
        self.canvas.brush_enabled = checked
        self.canvas.setCursor(Qt.CursorShape.CrossCursor if checked else Qt.CursorShape.ArrowCursor)
        self._sync_adaptive_ui()
        self.canvas.update()

    def _on_brush_size(self) -> None:
        self.canvas.brush_radius = self.sld_brush.value()
        self.canvas.update()

    def _on_mode_changed(self) -> None:
        self._sync_adaptive_ui()
        self._schedule_live_update()

    def _on_detect_param_changed(self) -> None:
        self._det_key = None
        self._sync_adaptive_ui()
        self._schedule_live_update()

    def _schedule_live_update(self) -> None:
        if self._current is not None:
            self._live_timer.start()

    def _reset_controls(self) -> None:
        self.cmb_mode.setCurrentIndex(0)
        self.cmb_corner.setCurrentIndex(0)
        self.sld_sens.setValue(55)
        self.sld_alpha.setValue(100)
        self.sld_pad.setValue(2)
        self.sld_rad.setValue(4)
        self.chk_force.setChecked(False)
        self.chk_strip.setChecked(True)
        self.chk_icc.setChecked(True)
        self.canvas.clear_manual_mask()
        self._on_detect_param_changed()

    def _current_options(self) -> RemoveOptions:
        return RemoveOptions(
            mode=self.cmb_mode.currentData(),
            corner_mode=self.cmb_corner.currentData(),
            sensitivity=self.sld_sens.value() / 100.0,
            alpha_strength=self.sld_alpha.value() / 100.0,
            mask_padding=self.sld_pad.value(),
            inpaint_radius=self.sld_rad.value(),
            force_remove=self.chk_force.isChecked(),
        )

    def _recompute_preview(self, reset_mask: bool = False) -> None:
        if self._current is None:
            return
        opts = self._current_options()
        det_key = (str(self._current.path), opts.corner_mode, self.sld_sens.value())
        if self._cached_det is None or self._det_key != det_key:
            self._cached_det = detect_watermark(
                self._current.rgb,
                corner_mode=opts.corner_mode,
                sensitivity=opts.sensitivity,
            )
            self._det_key = det_key

        manual = None if reset_mask else self.canvas.manual_mask()
        res = remove_watermark(
            self._current.rgb,
            options=opts,
            manual_mask=manual,
            cached_detection=self._cached_det,
        )
        self._last_output_rgb = res.image
        self._last_method = res.method_used

        if reset_mask:
            self.canvas.set_images(self._current.rgb, res.image, detection=res.detection, reset_mask=True)
        else:
            self.canvas.set_after_only(res.image, detection=res.detection)

        d = res.detection
        conf_pct = int(round(d.confidence * 100))
        self.conf_bar.setValue(conf_pct)
        self.lbl_conf.setText(f"{conf_pct}%")
        if d.found:
            self.badge_det.setText(f"Sparkle {conf_pct}% · {d.corner} ({d.size}px) · {res.method_used}")
            self.badge_det.setObjectName("badgeClean" if res.applied else "badgeWarn")
        elif res.applied:
            self.badge_det.setText(f"Applied ({res.method_used})")
            self.badge_det.setObjectName("badgeClean")
        else:
            self.badge_det.setText(f"No sparkle ({conf_pct}%)")
            self.badge_det.setObjectName("badgeNeutral")

        m = self._current.metadata
        if not self.chk_strip.isChecked():
            self.badge_meta.setText("Metadata kept (strip off)")
            self.badge_meta.setObjectName("badgeWarn")
        elif m.ai_flags_count > 0:
            self.badge_meta.setText(f"{m.ai_flags_count} AI tag(s) will be chopped")
            self.badge_meta.setObjectName("badgeWarn")
        elif m.findings:
            self.badge_meta.setText(f"{len(m.findings)} tag(s) will be stripped")
            self.badge_meta.setObjectName("badgeNeutral")
        else:
            self.badge_meta.setText("Metadata Clean")
            self.badge_meta.setObjectName("badgeClean")

        self._refresh_badges()
        self.lbl_status.setText(
            f"{self._current.path.name} — {m.width}×{m.height} {m.file_format} · {m.summary()}"
        )

    def _update_risk_pills(self, meta: MetadataReport) -> None:
        cats = [f.category.upper() for f in meta.findings]
        ai_cats = [f.category.upper() for f in meta.findings if f.is_ai_flag]

        has_c2pa = any("C2PA" in c or "JUMBF" in c for c in cats)
        has_xmp_ai = any("XMP" in c for c in ai_cats)
        has_xmp = any("XMP" in c for c in cats)
        has_exif_ai = any("EXIF" in c for c in ai_cats)
        has_exif = any("EXIF" in c for c in cats)
        other_cnt = sum(1 for c in cats if not any(k in c for k in ("C2PA", "JUMBF", "XMP", "EXIF")))

        self.pill_c2pa.setText("C2PA Found" if has_c2pa else "C2PA Clean")
        self.pill_c2pa.setObjectName("badgeDanger" if has_c2pa else "badgeClean")

        self.pill_xmp.setText("XMP AI" if has_xmp_ai else ("XMP Found" if has_xmp else "XMP Clean"))
        self.pill_xmp.setObjectName("badgeWarn" if has_xmp_ai else ("badgeNeutral" if has_xmp else "badgeClean"))

        self.pill_exif.setText("EXIF AI" if has_exif_ai else ("EXIF Found" if has_exif else "EXIF Clean"))
        self.pill_exif.setObjectName("badgeWarn" if has_exif_ai else ("badgeNeutral" if has_exif else "badgeClean"))

        self.pill_chunks.setText(f"Chunks: {other_cnt}" if other_cnt else "Chunks Clean")
        self.pill_chunks.setObjectName("badgeWarn" if other_cnt else "badgeClean")
        self._refresh_badges()

    def _refresh_badges(self) -> None:
        for w in (self.badge_det, self.badge_meta, self.pill_c2pa, self.pill_xmp, self.pill_exif, self.pill_chunks):
            w.style().unpolish(w)
            w.style().polish(w)

    def _populate_metadata_table(self, meta: MetadataReport) -> None:
        self.lbl_meta_head.setText(f"Audit for {Path(meta.path).name}: {meta.summary()}")
        self.meta_table.setRowCount(len(meta.findings))
        for r, f in enumerate(meta.findings):
            it_cat = QTableWidgetItem(f.category)
            it_key = QTableWidgetItem(f.key)
            it_val = QTableWidgetItem(f.value)
            if f.is_ai_flag:
                col = QColor("#F1C474")
                it_cat.setForeground(col)
                it_key.setForeground(col)
            self.meta_table.setItem(r, 0, it_cat)
            self.meta_table.setItem(r, 1, it_key)
            self.meta_table.setItem(r, 2, it_val)

    # ------------------------------------------------------------ save / batch
    def _save_current(self) -> None:
        if self._current is None or self._last_output_rgb is None:
            return
        self._output_dir.mkdir(parents=True, exist_ok=True)
        out_fmt = self.cmb_fmt.currentData()
        suffix = self.txt_suffix.text().strip() or "_chopped"
        dest = unique_output_path(self._current.path, self._output_dir, suffix=suffix, out_ext=out_fmt)
        try:
            pil_out = compose_pil(self._last_output_rgb, self._current.alpha_channel)
            save_clean_image(
                pil_out,
                dest,
                source_icc=self._current.icc_profile,
                keep_icc=self.chk_icc.isChecked(),
                output_format=out_fmt or None,
                jpeg_quality=self.sld_qual.value(),
            )
            after = inspect_metadata(dest)
            self.lbl_status.setText(
                f"Saved chopped image: {dest.name} · AI tags: {self._current.metadata.ai_flags_count} → {after.ai_flags_count}"
            )
            self.badge_meta.setText(f"Saved · {after.ai_flags_count} AI tags")
            self.badge_meta.setObjectName("badgeClean")
            self._refresh_badges()
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, f"Failed to save image:\n{exc}")

    def _run_batch(self) -> None:
        if not self._paths or self._batch_worker is not None:
            return
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self.btn_batch.setEnabled(False)
        self.btn_save.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setRange(0, len(self._paths))
        self.progress.setValue(0)

        self._batch_worker = BatchWorker(
            list(self._paths),
            self._output_dir,
            self._current_options(),
            self.chk_strip.isChecked(),
            self.chk_icc.isChecked(),
            self.txt_suffix.text().strip() or "_chopped",
            self.cmb_fmt.currentData(),
            self.sld_qual.value(),
        )
        self._batch_worker.progress.connect(self._on_batch_progress)
        self._batch_worker.item_done.connect(self._on_batch_item_done)
        self._batch_worker.item_error.connect(self._on_batch_item_error)
        self._batch_worker.finished_all.connect(self._on_batch_finished)
        self._batch_worker.start()

    def _on_batch_progress(self, done: int, total: int, name: str) -> None:
        self.progress.setValue(done)
        self.lbl_status.setText(f"Batch chopping {done}/{total}: {name}")

    def _on_batch_item_done(self, src: str, dst: str, b_ai: int, a_ai: int, method: str) -> None:
        for i, p in enumerate(self._paths):
            if str(p) == src:
                item = self.queue_list.item(i)
                if item:
                    item.setText(f"✓ {p.name} ({b_ai}→{a_ai} AI)")
                break

    def _on_batch_item_error(self, src: str, err: str) -> None:
        for i, p in enumerate(self._paths):
            if str(p) == src:
                item = self.queue_list.item(i)
                if item:
                    item.setText(f"✕ {p.name}")
                    item.setToolTip(err)
                break

    def _on_batch_finished(self, ok_count: int, err_count: int) -> None:
        self._batch_worker = None
        self.progress.setVisible(False)
        self.btn_batch.setEnabled(bool(self._paths))
        self.btn_save.setEnabled(self._current is not None)
        self.lbl_status.setText(
            f"Batch complete — {ok_count} chopped, {err_count} failed → {self._output_dir}"
        )
