src = open('reminders.py', encoding='utf-8').read()

old = '''        lines = [f"Приближающиеся дедлайны (ближайшие {days} дней):"]
        for ddate, dtype, ctitle in rows:
            lines.append(f"• {ddate} — {dtype} — {ctitle}")
        QMessageBox.information(parent, "Дедлайны", "\\n".join(lines))'''
new = '''        _show_deadlines_dialog(parent, rows, days)'''
assert old in src, "d1"
src = src.replace(old, new, 1)

old = "def check_upcoming_deadlines(parent, days=7):"
new = '''def _show_deadlines_dialog(parent, rows, days):
    """Диалог, который растягивается под содержимое."""
    dlg = QDialog(parent)
    dlg.setWindowTitle("Дедлайны")
    layout = QVBoxLayout(dlg)
    header = QLabel(f"Приближающиеся дедлайны (ближайшие {days} дней):")
    header.setStyleSheet("font-size: 14px; font-weight: 600;")
    layout.addWidget(header)
    for ddate, dtype, ctitle in rows:
        line = QLabel(f"• {ddate} — {dtype} — {ctitle}")
        line.setWordWrap(True)
        line.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(line)
    ok = QPushButton("ОК")
    ok.clicked.connect(dlg.accept)
    layout.addWidget(ok)
    dlg.setMinimumWidth(430)
    dlg.adjustSize()
    dlg.exec()


def check_upcoming_deadlines(parent, days=7):'''
assert old in src, "d2"
src = src.replace(old, new, 1)

old = "from PyQt6.QtCore import QDateTime\n"
new = "from PyQt6.QtCore import QDateTime, Qt\n"
assert old in src, "d3"
src = src.replace(old, new, 1)

open('reminders.py', 'w', encoding='utf-8').write(src)
print("OK: диалог дедлайнов растягивается")
