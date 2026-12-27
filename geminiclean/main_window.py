"""GeminiClean main studio window — dynamic real-time watermark & AI metadata cleaner."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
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
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geminiclean import APP_NAME, APP_SUBTITLE, APP_VERSION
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


class BatchWorker(QThread):
    progress = Signal(int, int, str)  # done, total, filename
    item_done = Signal(str, str, int, int, str)  # src, dst, before_ai, after_ai, method
    item_error = Signal(str, str)
    finished_all = Signal(int, int)

    def __init__(
        self,
        paths: List[Path],
        out_dir: Path,
        options: RemoveOptions,
        keep_icc: bool,
        suffix: str,
        out_fmt: str,
        quality: int,
    ) -> None:
        super().__init__()
        self.paths = paths
        self.out_dir = out_dir
        self.options = options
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
                    strip_metadata=True,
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
        self.resize(1320, 820)
        self.setMinimumSize(1020, 680)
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

        default_out = Path.home() / "Pictures" / "GeminiClean"
        self._output_dir = default_out

        # Debounce timer for live slider updates (instant feel without UI stutter)
        self._live_timer = QTimer(self)
        self._live_timer.setSingleShot(True)
        self._live_timer.setInterval(95)
        self._live_timer.timeout.connect(self._recompute_preview)

        self._build_ui()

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
        logo_lbl.setPixmap(make_svg_icon("sparkle", "#8C92F6", 20).pixmap(20, 20))
        tb.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        trow = QHBoxLayout()
        trow.setSpacing(8)
        t = QLabel(APP_NAME)
        t.setObjectName("title")
        ver = QLabel(f"v{APP_VERSION}")
        ver.setObjectName("badgeVer")
        trow.addWidget(t)
        trow.addWidget(ver)
        trow.addStretch()
        title_col.addLayout(trow)
        sub = QLabel("Local, private Gemini sparkle remover & AI metadata stripper (C2PA · XMP · EXIF · PNG)")
        sub.setObjectName("muted")
        title_col.addWidget(sub)
        tb.addLayout(title_col)

        tb.addStretch()

        self.badge_privacy = QLabel("100% Offline · Zero Uploads")
        self.badge_privacy.setObjectName("badgeClean")
        tb.addWidget(self.badge_privacy)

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

        self.lbl_status = QLabel("Ready — drop any Gemini image or folder to inspect watermark & AI metadata.")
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
        self.progress.setVisible(False)
        sl.addWidget(self.progress)

        outer.addWidget(sbar)

    def _build_left_queue(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(250)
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

        b_clr_mask = QPushButton("Clear Mask")
        b_clr_mask.clicked.connect(lambda: self.canvas.clear_manual_mask())
        bl.addWidget(b_clr_mask)

        b_fit = QPushButton("Fit")
        b_fit.setFixedWidth(44)
        b_fit.clicked.connect(lambda: self.canvas.set_zoom(1.0))
        b_z2 = QPushButton("2×")
        b_z2.setFixedWidth(40)
        b_z2.clicked.connect(lambda: self.canvas.set_zoom(2.0))
        bl.addWidget(b_fit)
        bl.addWidget(b_z2)

        lay.addWidget(bar)

        self.canvas = CompareCanvas()
        self.canvas.files_dropped.connect(self.add_paths)
        self.canvas.mask_updated.connect(self._schedule_live_update)
        lay.addWidget(self.canvas, 1)

        return wrap

    def _build_right_sidebar(self) -> QTabWidget:
        tabs = QTabWidget()
        tabs.setFixedWidth(340)

        # ---- Tab 1: Dynamic Cleaner Controls
        t_clean = QWidget()
        cl = QVBoxLayout(t_clean)
        cl.setContentsMargins(12, 9, 12, 10)
        cl.setSpacing(6)

        # Engine & Corner
        mode_lbl = QLabel("REMOVAL ENGINE")
        mode_lbl.setObjectName("eyebrow")
        cl.addWidget(mode_lbl)
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem("Auto (Best: Hybrid / Alpha / Inpaint)", "auto")
        self.cmb_mode.addItem("Reverse Alpha-Blending (Zero Blur)", "alpha")
        self.cmb_mode.addItem("Hybrid (Reverse Alpha + Rim Polish)", "hybrid")
        self.cmb_mode.addItem("Smart Inpaint (Opaque / Colored Logo)", "inpaint")
        self.cmb_mode.currentIndexChanged.connect(self._schedule_live_update)
        cl.addWidget(self.cmb_mode)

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

        # Dynamic Sliders
        self.sld_sens, self.lbl_sens = self._add_slider(cl, "Detection Sensitivity", 0, 100, 55, "%", self._on_detect_param_changed)
        self.sld_alpha, self.lbl_alpha = self._add_slider(cl, "Alpha Strength", 40, 160, 100, "%", self._schedule_live_update)
        self.sld_pad, self.lbl_pad = self._add_slider(cl, "Mask Edge Padding", 0, 10, 2, " px", self._schedule_live_update)
        self.sld_rad, self.lbl_rad = self._add_slider(cl, "Inpaint Radius", 2, 14, 4, " px", self._schedule_live_update)
        self.sld_brush, self.lbl_brush = self._add_slider(cl, "Manual Brush Size", 4, 60, 18, " px", self._on_brush_size)

        self.chk_force = QCheckBox("Force remove at canonical corner if missed")
        self.chk_force.toggled.connect(self._schedule_live_update)
        cl.addWidget(self.chk_force)

        self.chk_icc = QCheckBox("Keep ICC color profile (accurate colors)")
        self.chk_icc.setChecked(True)
        cl.addWidget(self.chk_icc)

        # Output Format Row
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
        self.txt_suffix = QLineEdit("_clean")
        self.txt_suffix.setPlaceholderText("_clean")
        self.txt_suffix.setFixedWidth(96)
        self.txt_suffix.setTextMargins(2, 0, 2, 0)
        fmt_row.addWidget(self.cmb_fmt, 1)
        fmt_row.addWidget(self.txt_suffix)
        cl.addLayout(fmt_row)

        self.sld_qual, self.lbl_qual = self._add_slider(cl, "JPEG / WEBP Quality", 75, 100, 95, "", lambda: None)

        cl.addStretch()

        # Action Buttons
        self.btn_save = QPushButton("  Save Clean Image")
        self.btn_save.setObjectName("primary")
        self.btn_save.setIcon(make_svg_icon("save", "#FFFFFF", 16))
        self.btn_save.setMinimumHeight(36)
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save_current)
        cl.addWidget(self.btn_save)

        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.btn_batch = QPushButton(" Batch Clean All")
        self.btn_batch.setObjectName("successBtn")
        self.btn_batch.setIcon(make_svg_icon("batch", "#7CE6BA", 15))
        self.btn_batch.setEnabled(False)
        self.btn_batch.clicked.connect(self._run_batch)
        b_reset = QPushButton(" Reset")
        b_reset.setIcon(make_svg_icon("reset", "#9AA4B7", 14))
        b_reset.clicked.connect(self._reset_controls)
        row2.addWidget(self.btn_batch, 1)
        row2.addWidget(b_reset)
        cl.addLayout(row2)

        tabs.addTab(t_clean, make_svg_icon("sliders", "#CBD5E1", 15), "Cleaner")

        # ---- Tab 2: AI Metadata Inspector & Audit
        t_meta = QWidget()
        ml = QVBoxLayout(t_meta)
        ml.setContentsMargins(10, 10, 10, 10)
        ml.setSpacing(8)

        self.lbl_meta_head = QLabel("Load an image to audit C2PA, XMP, EXIF & PNG AI chunks.")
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
            "All saved files are rewritten from raw pixels only — stripping C2PA/JUMBF, XMP, EXIF, IPTC, comments, and PNG text chunks.\n\n"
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
        return sld, lv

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
            "Images (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff)",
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
        self.lbl_meta_head.setText("Load an image to audit C2PA, XMP, EXIF & PNG AI chunks.")
        self.lbl_qcount.setText("0")
        self.badge_det.setText("No image")
        self.badge_det.setObjectName("badgeNeutral")
        self.badge_meta.setText("Metadata: —")
        self.badge_meta.setObjectName("badgeNeutral")
        self._refresh_badges()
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
        self.canvas.update()

    def _on_brush_size(self) -> None:
        self.canvas.brush_radius = self.sld_brush.value()
        self.canvas.update()

    def _on_detect_param_changed(self) -> None:
        self._det_key = None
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

        # Update dynamic badges
        d = res.detection
        if d.found:
            self.badge_det.setText(f"Sparkle {int(d.confidence * 100)}% · {d.corner} ({d.size}px) · {res.method_used}")
            self.badge_det.setObjectName("badgeClean" if res.applied else "badgeWarn")
        elif res.applied:
            self.badge_det.setText(f"Applied ({res.method_used})")
            self.badge_det.setObjectName("badgeClean")
        else:
            self.badge_det.setText(f"No sparkle ({int(d.confidence * 100)}%)")
            self.badge_det.setObjectName("badgeNeutral")

        m = self._current.metadata
        if m.ai_flags_count > 0:
            self.badge_meta.setText(f"{m.ai_flags_count} AI tag(s) will be stripped")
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

    def _refresh_badges(self) -> None:
        for w in (self.badge_det, self.badge_meta):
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
        suffix = self.txt_suffix.text().strip() or "_clean"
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
                f"Saved clean image: {dest.name} · AI tags: {self._current.metadata.ai_flags_count} → {after.ai_flags_count}"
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
            self.chk_icc.isChecked(),
            self.txt_suffix.text().strip() or "_clean",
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
        self.lbl_status.setText(f"Batch cleaning {done}/{total}: {name}")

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
            f"Batch complete — {ok_count} cleaned, {err_count} failed → {self._output_dir}"
        )
