"""Application-wide QSS dark theme stylesheet."""

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background: #0B1120;
    color: #E5E7EB;
    font-family: 'Inter', 'Segoe UI', 'Ubuntu', 'Helvetica Neue', sans-serif;
    font-size: 9.5pt;
}
QToolTip {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #38BDF8;
    border-radius: 6px;
    padding: 8px 10px;
    font-size: 9pt;
}
#heading {
    font-size: 20pt;
    font-weight: 700;
    color: #F8FAFC;
}
#subtitle {
    color: #94A3B8;
    font-size: 9pt;
}
#status {
    color: #34D399;
    background: #12352F;
    border: 1px solid #1D5A4C;
    border-radius: 10px;
    padding: 6px 12px;
    font-size: 8.5pt;
    font-weight: 700;
}
#status[state="running"] {
    color: #67E8F9;
    background: #083344;
    border: 1px solid #0891B2;
}
#status[state="simulating"] {
    color: #93C5FD;
    background: #172554;
    border: 1px solid #1D4ED8;
}
#status[state="completed"] {
    color: #FCD34D;
    background: #422006;
    border: 1px solid #92400E;
}
#status[state="failed"] {
    color: #FCA5A5;
    background: #451A1A;
    border: 1px solid #B91C1C;
}
#status[state="cancelled"] {
    color: #CBD5E1;
    background: #1E293B;
    border: 1px solid #475569;
}
#status[state="outdated"] {
    color: #FDBA74;
    background: #431407;
    border: 1px solid #C2410C;
}
#errorBanner {
    background: #451A1A;
    color: #FECACA;
    border: 1px solid #991B1B;
    border-radius: 8px;
    padding: 8px 12px;
    font-weight: 600;
}
#panel, #metricCard {
    background: #151F31;
    border: 1px solid #263449;
    border-radius: 12px;
}
#sectionTitle {
    color: #93C5FD;
    font-size: 8.5pt;
    font-weight: 700;
    letter-spacing: 1px;
}
#fieldLabel {
    color: #CBD5E1;
    font-size: 8.5pt;
    font-weight: 500;
}
#mutedNote {
    color: #94A3B8;
    font-size: 8pt;
}
#infoButton {
    background: #1E293B;
    color: #38BDF8;
    border: 1px solid #334155;
    border-radius: 9px;
    font-size: 8pt;
    font-weight: 700;
    padding: 0px;
}
#infoButton:hover {
    background: #0284C7;
    color: #FFFFFF;
    border: 1px solid #38BDF8;
}
#fieldResetButton {
    background: transparent;
    color: #94A3B8;
    border: 1px solid transparent;
    border-radius: 5px;
    font-size: 10pt;
    padding: 0px;
}
#fieldResetButton:hover {
    background: #1E293B;
    color: #38BDF8;
    border: 1px solid #334155;
}
#fieldResetButton:disabled {
    color: #475569;
}
#stepperButton {
    background: #1E293B;
    color: #E2E8F0;
    border: 1px solid #334155;
    border-radius: 7px;
    font-size: 12pt;
    font-weight: 700;
    padding: 0px;
}
#stepperButton:hover {
    background: #33465F;
    border: 1px solid #38BDF8;
    color: #FFFFFF;
}
#stepperButton:pressed {
    background: #2563EB;
}
#stepperButton:disabled {
    background: #0F172A;
    color: #475569;
    border: 1px solid #1E293B;
}
QDoubleSpinBox, QSpinBox, QComboBox {
    background: #0F172A;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 5px 9px;
    min-height: 20px;
    color: #F8FAFC;
    selection-background-color: #2563EB;
}
QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
    border: 1px solid #38BDF8;
}
QDoubleSpinBox:disabled, QSpinBox:disabled, QComboBox:disabled {
    color: #64748B;
    background: #0B1120;
    border: 1px solid #1E293B;
}
QCheckBox {
    color: #CBD5E1;
    spacing: 8px;
    font-size: 9pt;
}
QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border-radius: 4px;
    border: 1px solid #475569;
    background: #0F172A;
}
QCheckBox::indicator:checked {
    background: #2563EB;
    border: 1px solid #3B82F6;
}
QCheckBox:disabled {
    color: #64748B;
}
QPushButton {
    background: #253247;
    color: #E2E8F0;
    border: 1px solid #3B4B63;
    border-radius: 8px;
    padding: 7px 10px;
    font-weight: 600;
}
QPushButton:hover {
    background: #33465F;
}
QPushButton:disabled {
    background: #141D2E;
    color: #475569;
    border: 1px solid #1E293B;
}
#primaryButton {
    background: #2563EB;
    border: 1px solid #3B82F6;
    color: white;
    padding: 9px;
}
#primaryButton:hover {
    background: #1D4ED8;
}
#cancelButton {
    background: #7F1D1D;
    border: 1px solid #B91C1C;
    color: #FEE2E2;
    padding: 9px;
}
#cancelButton:hover {
    background: #991B1B;
}
#resetAllButton {
    background: #1E293B;
    border: 1px solid #475569;
    color: #CBD5E1;
    padding: 8px;
}
#resetAllButton:hover {
    background: #334155;
    border: 1px solid #F59E0B;
    color: #FCD34D;
}
#playButton {
    background: #047857;
    border: 1px solid #059669;
    color: white;
    padding: 9px;
}
#playButton:hover {
    background: #065F46;
}
#playButton[playing="true"] {
    background: #B45309;
    border: 1px solid #D97706;
}
#playButton[playing="true"]:hover {
    background: #92400E;
}
#metricTitle {
    color: #94A3B8;
    font-size: 7.5pt;
    font-weight: 700;
}
#metricValue {
    color: #F8FAFC;
    font-size: 15pt;
    font-weight: 700;
}
#metricUnit {
    color: #94A3B8;
    font-size: 8pt;
}
#timelineText {
    color: #38BDF8;
    font-weight: 700;
}
#summary {
    color: #CBD5E1;
    font-weight: 600;
    font-size: 8.8pt;
}
#separator {
    color: #263449;
}
QTabWidget::pane {
    border: 1px solid #263449;
    border-radius: 10px;
    background: #151F31;
    top: -1px;
}
QTabBar::tab {
    background: #0F172A;
    color: #94A3B8;
    border: 1px solid #263449;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 7px 14px;
    margin-right: 4px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background: #151F31;
    color: #F8FAFC;
    border-color: #38BDF8;
}
QTabBar::tab:hover:!selected {
    background: #1E293B;
    color: #E2E8F0;
}
QTableWidget {
    background: #0F172A;
    color: #E2E8F0;
    gridline-color: #263449;
    border: 1px solid #263449;
    border-radius: 8px;
}
QHeaderView::section {
    background: #1E293B;
    color: #93C5FD;
    padding: 6px;
    border: 1px solid #263449;
    font-weight: 700;
}
QSlider::groove:horizontal {
    height: 5px;
    background: #334155;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #38BDF8;
    width: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QComboBox QAbstractItemView {
    background: #152238;
    color: #E5E7EB;
    selection-background-color: #2563EB;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollBar:vertical {
    background: #0F172A;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 4px;
    min-height: 24px;
}
"""
