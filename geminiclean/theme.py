"""Calm, low-glare obsidian/slate QSS design system for AI Meta Chopper."""

COLORS = {
    "bg_canvas": "#0E1015",
    "bg_panel": "#13161D",
    "bg_card": "#181C25",
    "bg_elevated": "#1F2430",
    "border": "#242B39",
    "border_hover": "#354056",
    "text": "#E7ECF4",
    "text_muted": "#9AA4B7",
    "text_dim": "#6B7487",
    "accent": "#7C82F0",
    "accent_sky": "#5BA8D8",
    "success": "#3FC08A",
    "warning": "#D9A34E",
    "danger": "#DF6B75",
}

QSS = """
QMainWindow, QWidget#root {
    background-color: #0E1015;
    color: #E7ECF4;
    font-family: "Segoe UI", "Inter", system-ui, sans-serif;
    font-size: 13px;
}

QWidget {
    color: #E7ECF4;
    font-family: "Segoe UI", "Inter", system-ui, sans-serif;
}

QFrame#panel, QFrame#topbar, QFrame#statusbar {
    background-color: #13161D;
    border: 1px solid #202633;
    border-radius: 12px;
}

QFrame#card {
    background-color: #181C25;
    border: 1px solid #242B39;
    border-radius: 10px;
}

QFrame#modeTip {
    background-color: rgba(124, 130, 240, 0.08);
    border: 1px solid rgba(124, 130, 240, 0.28);
    border-radius: 9px;
}

QFrame#roadmapCard {
    background-color: rgba(79, 179, 224, 0.07);
    border: 1px solid rgba(79, 179, 224, 0.26);
    border-radius: 9px;
}

QLabel#title {
    font-size: 17px;
    font-weight: 700;
    color: #F2F5FA;
}

QLabel#eyebrow {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.8px;
    color: #8E98AC;
}

QLabel#muted {
    color: #9AA4B7;
    font-size: 12px;
}

QLabel#badgeVer {
    background-color: rgba(124, 130, 240, 0.16);
    border: 1px solid rgba(124, 130, 240, 0.36);
    color: #B4B8FA;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 10.5px;
    font-weight: 700;
}

QLabel#badgeClean {
    background-color: rgba(63, 192, 138, 0.14);
    border: 1px solid rgba(63, 192, 138, 0.36);
    color: #6CE0B0;
    border-radius: 9px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#badgeWarn {
    background-color: rgba(217, 163, 78, 0.14);
    border: 1px solid rgba(217, 163, 78, 0.36);
    color: #F1C474;
    border-radius: 9px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#badgeNeutral {
    background-color: #1F2430;
    border: 1px solid #2D3546;
    color: #9AA4B7;
    border-radius: 9px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#badgeDanger {
    background-color: rgba(223, 107, 117, 0.14);
    border: 1px solid rgba(223, 107, 117, 0.40);
    color: #F49AA2;
    border-radius: 9px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#badgeInfo {
    background-color: rgba(79, 179, 224, 0.14);
    border: 1px solid rgba(79, 179, 224, 0.36);
    color: #82CCF0;
    border-radius: 9px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#supportBtn {
    background-color: rgba(219, 97, 162, 0.14);
    border: 1px solid rgba(219, 97, 162, 0.36);
    color: #F0A6CB;
    font-weight: 700;
    padding: 6px 12px;
}

QPushButton#supportBtn:hover {
    background-color: rgba(219, 97, 162, 0.24);
    border-color: rgba(219, 97, 162, 0.52);
}

QLabel:disabled {
    color: #565F73;
}

QSlider:disabled::sub-page:horizontal {
    background: #2B3242;
}

QSlider:disabled::handle:horizontal {
    background: #5C6475;
    border-color: #3B4254;
}

QPushButton {
    background-color: #1F2430;
    border: 1px solid #2D3546;
    border-radius: 8px;
    padding: 7px 12px;
    color: #E7ECF4;
    font-size: 12.5px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #272E3D;
    border-color: #3D4962;
}

QPushButton:pressed {
    background-color: #191E28;
}

QPushButton:checked {
    background-color: rgba(124, 130, 240, 0.18);
    border-color: #7C82F0;
    color: #D2D5FF;
}

QPushButton:disabled {
    background-color: #151820;
    border-color: #202530;
    color: #5C6475;
}

QPushButton#primary {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6E75EA, stop:1 #4B98CA);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #FFFFFF;
    font-weight: 700;
    padding: 8px 14px;
    min-height: 22px;
}

QPushButton#primary:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7B82F2, stop:1 #58A5D6);
}

QPushButton#successBtn {
    background-color: rgba(63, 192, 138, 0.18);
    border: 1px solid rgba(63, 192, 138, 0.48);
    color: #7CE6BA;
    font-weight: 700;
    padding: 8px 14px;
}

QPushButton#successBtn:hover {
    background-color: rgba(63, 192, 138, 0.28);
}

QLineEdit, QComboBox {
    background-color: #0E1015;
    border: 1px solid #262E3D;
    border-radius: 7px;
    padding: 6px 9px;
    color: #E7ECF4;
    font-size: 12.5px;
    selection-background-color: #5A62D6;
}

QLineEdit:focus, QComboBox:focus {
    border-color: #7C82F0;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background-color: #181C25;
    border: 1px solid #30394D;
    selection-background-color: #2A3248;
    color: #E7ECF4;
    outline: 0;
}

QSlider::groove:horizontal {
    height: 5px;
    background: #232A38;
    border-radius: 2px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6E75EA, stop:1 #4FA4D6);
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: #F2F5FA;
    border: 2px solid #7C82F0;
    width: 14px;
    height: 14px;
    margin: -6px 0;
    border-radius: 8px;
}

QCheckBox {
    spacing: 8px;
    font-size: 12.5px;
    color: #D2D9E6;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #343E52;
    background: #0E1015;
}

QCheckBox::indicator:checked {
    background: #6E75EA;
    border-color: #8A90F6;
}

QListWidget {
    background-color: #0E1015;
    border: 1px solid #202633;
    border-radius: 9px;
    padding: 4px;
    outline: 0;
}

QListWidget::item {
    border-radius: 7px;
    padding: 7px 8px;
    margin: 2px 0;
    color: #DCE2EE;
}

QListWidget::item:selected {
    background-color: #1E2536;
    border: 1px solid rgba(124, 130, 240, 0.45);
}

QListWidget::item:hover:!selected {
    background-color: #161A23;
}

QTabWidget::pane {
    border: 1px solid #202633;
    border-radius: 10px;
    background-color: #13161D;
    top: -1px;
}

QTabBar::tab {
    background: #13161D;
    border: 1px solid #202633;
    border-bottom: none;
    padding: 7px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    color: #8E98AC;
    font-size: 12.5px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background: #181C25;
    color: #F2F5FA;
    border-color: #323B50;
}

QTableWidget {
    background-color: #0E1015;
    border: 1px solid #202633;
    border-radius: 8px;
    gridline-color: #1B202B;
    font-size: 11.5px;
    alternate-background-color: #12151C;
}

QHeaderView::section {
    background-color: #181C25;
    color: #8E98AC;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #242B39;
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
}

QProgressBar {
    background-color: #0E1015;
    border: 1px solid #202633;
    border-radius: 5px;
    height: 8px;
    text-align: center;
    font-size: 0px;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6E75EA, stop:1 #3FC08A);
    border-radius: 4px;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: #2C3445;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""
