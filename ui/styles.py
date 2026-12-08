"""Modern Windows 11-inspired Dark and Light stylesheets."""

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #111318;
    color: #E5E7EB;
    font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
    font-size: 13px;
}

QFrame#Sidebar {
    background-color: #171A21;
    border-right: 1px solid #262B36;
}

QLabel#AppTitle {
    font-size: 16px;
    font-weight: 700;
    color: #F9FAFB;
}

QLabel#AppSubtitle {
    font-size: 11px;
    color: #9CA3AF;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #9CA3AF;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: #212631;
    color: #F3F4F6;
}

QPushButton#NavButton[active="true"] {
    background-color: #1E3A5F;
    color: #60A5FA;
    font-weight: 600;
}

QFrame#Card {
    background-color: #181C24;
    border: 1px solid #272D3A;
    border-radius: 12px;
}

QLabel#SectionTitle {
    font-size: 20px;
    font-weight: 700;
    color: #F9FAFB;
}

QLabel#CardTitle {
    font-size: 12px;
    font-weight: 600;
    color: #9CA3AF;
}

QLabel#MetricValue {
    font-size: 24px;
    font-weight: 700;
    color: #F9FAFB;
}

QLabel#MetricSub {
    font-size: 12px;
    color: #9CA3AF;
}

QPushButton {
    background-color: #232834;
    color: #F3F4F6;
    border: 1px solid #323949;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2D3444;
    border-color: #4B5563;
}

QPushButton:disabled {
    background-color: #191D26;
    color: #6B7280;
    border-color: #232834;
}

QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}

QPushButton#DangerButton {
    background-color: #DC2626;
    color: #FFFFFF;
    border: 1px solid #EF4444;
    font-weight: 600;
}

QPushButton#DangerButton:hover {
    background-color: #B91C1C;
}

QPushButton#ExitAppButton {
    background-color: #3F1D24;
    color: #FCA5A5;
    border: 1px solid #7F1D1D;
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 600;
}

QPushButton#ExitAppButton:hover {
    background-color: #991B1B;
    color: #FFFFFF;
    border-color: #DC2626;
}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #14171F;
    color: #F3F4F6;
    border: 1px solid #2E3545;
    border-radius: 8px;
    padding: 6px 10px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #3B82F6;
}

QTableWidget {
    background-color: #161A22;
    alternate-background-color: #1B202A;
    color: #E5E7EB;
    border: 1px solid #272D3A;
    border-radius: 10px;
    gridline-color: #232834;
    selection-background-color: #1E3A5F;
    selection-color: #FFFFFF;
}

QHeaderView::section {
    background-color: #1D222D;
    color: #9CA3AF;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #2C3342;
    font-weight: 600;
}

QProgressBar {
    background-color: #232834;
    border: none;
    border-radius: 5px;
    height: 8px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #3B82F6;
    border-radius: 5px;
}

QStatusBar {
    background-color: #151820;
    color: #9CA3AF;
    border-top: 1px solid #262B36;
}
"""

LIGHT_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #F3F4F6;
    color: #111827;
    font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
    font-size: 13px;
}

QFrame#Sidebar {
    background-color: #FFFFFF;
    border-right: 1px solid #E5E7EB;
}

QLabel#AppTitle {
    font-size: 16px;
    font-weight: 700;
    color: #111827;
}

QLabel#AppSubtitle {
    font-size: 11px;
    color: #6B7280;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #4B5563;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: #F3F4F6;
    color: #111827;
}

QPushButton#NavButton[active="true"] {
    background-color: #DBEAFE;
    color: #1D4ED8;
    font-weight: 600;
}

QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 12px;
}

QLabel#SectionTitle {
    font-size: 20px;
    font-weight: 700;
    color: #111827;
}

QLabel#CardTitle {
    font-size: 12px;
    font-weight: 600;
    color: #6B7280;
}

QLabel#MetricValue {
    font-size: 24px;
    font-weight: 700;
    color: #111827;
}

QLabel#MetricSub {
    font-size: 12px;
    color: #6B7280;
}

QPushButton {
    background-color: #FFFFFF;
    color: #1F2937;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #F9FAFB;
    border-color: #9CA3AF;
}

QPushButton:disabled {
    background-color: #F3F4F6;
    color: #9CA3AF;
    border-color: #E5E7EB;
}

QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #2563EB;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}

QPushButton#DangerButton {
    background-color: #DC2626;
    color: #FFFFFF;
    border: 1px solid #DC2626;
    font-weight: 600;
}

QPushButton#DangerButton:hover {
    background-color: #B91C1C;
}

QPushButton#ExitAppButton {
    background-color: #FEE2E2;
    color: #B91C1C;
    border: 1px solid #FCA5A5;
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 600;
}

QPushButton#ExitAppButton:hover {
    background-color: #DC2626;
    color: #FFFFFF;
    border-color: #B91C1C;
}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #FFFFFF;
    color: #111827;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    padding: 6px 10px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #2563EB;
}

QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F9FAFB;
    color: #111827;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    gridline-color: #F3F4F6;
    selection-background-color: #DBEAFE;
    selection-color: #1E3A8A;
}

QHeaderView::section {
    background-color: #F9FAFB;
    color: #4B5563;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #E5E7EB;
    font-weight: 600;
}

QProgressBar {
    background-color: #E5E7EB;
    border: none;
    border-radius: 5px;
    height: 8px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #2563EB;
    border-radius: 5px;
}

QStatusBar {
    background-color: #FFFFFF;
    color: #6B7280;
    border-top: 1px solid #E5E7EB;
}
"""
