"""Единый стиль приложения (QSS)."""
APP_QSS = """
QMainWindow, QDialog { background-color: #f5f6fa; }
QPushButton { background-color: #ffffff; border: 1px solid #cfd4dc;
              border-radius: 6px; padding: 6px 14px; }
QPushButton:hover { background-color: #e8f0fe; border-color: #7aa7e8; }
QPushButton:pressed { background-color: #d2e3fc; }
QPushButton:disabled { color: #9aa0a6; background-color: #eceff1; }
QLineEdit, QTextEdit, QComboBox { background: #ffffff; border: 1px solid #cfd4dc;
                                  border-radius: 6px; padding: 4px 8px; }
QLineEdit:focus, QTextEdit:focus, QComboBox:focus { border-color: #1a73e8; }
QTableWidget { background: #ffffff; alternate-background-color: #f4f6f8;
               gridline-color: #e0e3e7; border: 1px solid #dadce0; border-radius: 6px; }
QTableWidget::item:selected { background: #d2e3fc; color: #10254a; }
QHeaderView::section { background: #eef1f5; border: none;
                       border-bottom: 1px solid #d0d4da; padding: 6px; font-weight: 600; }
QTabWidget::pane { border: 1px solid #d0d4da; border-radius: 6px; background: #ffffff; }
QTabBar::tab { background: #eef1f5; padding: 6px 14px; border: 1px solid #d0d4da;
               border-bottom: none; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: #ffffff; font-weight: 600; }
QStatusBar { background: #eef1f5; color: #444444; }
QMenu { background: #ffffff; border: 1px solid #cfd4dc; border-radius: 6px; padding: 4px; }
QMenu::item { padding: 6px 24px; border-radius: 4px; }
QMenu::item:selected { background: #e8f0fe; }
"""
