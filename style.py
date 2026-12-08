"""Новогодняя тема оформления (зимняя палитра)."""
APP_QSS = """
QMainWindow, QDialog {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #eaf3fb, stop:1 #d7e6f2);
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #b8cfe0;
    border-radius: 8px;
    padding: 6px 14px;
    color: #17364f;
}
QPushButton:hover { background-color: #dcecf7; border-color: #2e7d32; }
QPushButton:pressed { background-color: #c9dfef; }
QPushButton:disabled { color: #90a4ae; background-color: #eceff1; border-color: #cfd8dc; }
QLineEdit, QTextEdit, QComboBox {
    background: #ffffff;
    border: 1px solid #b8cfe0;
    border-radius: 8px;
    padding: 4px 8px;
    color: #17364f;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus { border-color: #c62828; }
QTableWidget {
    background: #ffffff;
    alternate-background-color: #eef6ee;
    gridline-color: #cfd8dc;
    border: 1px solid #b8cfe0;
    border-radius: 8px;
    color: #17364f;
}
QTableWidget::item:selected { background: #c62828; color: #ffffff; }
QHeaderView::section {
    background: #17364f;
    color: #ffffff;
    border: none;
    border-right: 1px solid #2e5070;
    padding: 6px;
    font-weight: 600;
}
QTabWidget::pane { border: 1px solid #b8cfe0; border-radius: 8px; background: #ffffff; }
QTabBar::tab {
    background: #d7e6f2;
    color: #17364f;
    padding: 6px 14px;
    border: 1px solid #b8cfe0;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}
QTabBar::tab:selected { background: #ffffff; font-weight: 600; }
QStatusBar { background: #17364f; color: #eaf3fb; }
QLabel { color: #17364f; }
QMenu { background: #ffffff; border: 1px solid #b8cfe0; border-radius: 8px; padding: 4px; }
QMenu::item { padding: 6px 24px; border-radius: 4px; color: #17364f; }
QMenu::item:selected { background: #dcecf7; }
QMessageBox { background: #eaf3fb; }
QCheckBox { color: #17364f; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #b8cfe0;
                       border-radius: 4px; background: #ffffff; }
QCheckBox::indicator:checked { background: #2e7d32; border-color: #2e7d32; }
"""
