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
    font-size: 21pt;
    font-weight: 700;
    color: #F8FAFC;
}
#subtitle {
    color: #94A3B8;
    font-size: 9.5pt;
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
#status[state="invalid"] {
    color: #FCA5A5;
    background: #451A1A;
    border: 1px solid #7F1D1D;
}
#status[state="simulating"] {
    color: #93C5FD;
    background: #172554;
    border: 1px solid #1D4ED8;
}
#status[state="landed"] {
    color: #FCD34D;
    background: #422006;
    border: 1px solid #92400E;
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
    background: #334155;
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
QDoubleSpinBox, QComboBox {
    background: #0F172A;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 5px 9px;
    min-height: 20px;
    color: #F8FAFC;
    selection-background-color: #2563EB;
}
QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #38BDF8;
}
QDoubleSpinBox:disabled, QComboBox:disabled {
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
    padding: 8px 10px;
    font-weight: 600;
}
QPushButton:hover {
    background: #33465F;
}
#primaryButton {
    background: #2563EB;
    border: 1px solid #3B82F6;
    color: white;
    padding: 10px;
}
#primaryButton:hover {
    background: #1D4ED8;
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
    padding: 10px;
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
    font-size: 16pt;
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
    font-size: 9pt;
}
#separator {
    color: #263449;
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
