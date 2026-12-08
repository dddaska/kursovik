"""Напоминания и контроль дедлайнов."""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget, QWidget,
    QTableWidget, QTableWidgetItem, QPushButton, QMessageBox,
    QFormLayout, QComboBox, QDateTimeEdit
)
from PyQt6.QtCore import QDateTime, Qt
from database import get_connection


def _show_deadlines_dialog(parent, rows, days):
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


def check_upcoming_deadlines(parent, days=7):
    """Уведомление о дедлайнах в ближайшие days дней при входе."""
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT d.date, d.type, c.title
                       FROM deadline d
                       JOIN conference c ON d.conference_id=c.id
                       WHERE d.date >= CURDATE()
                         AND d.date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
                         AND d.is_deleted=0 AND c.is_deleted=0
                       ORDER BY d.date""", (days,))
        rows = cur.fetchall()
        if not rows:
            return
        _show_deadlines_dialog(parent, rows, days)
    except Exception as e:
        print(f"Ошибка проверки дедлайнов: {e}")
    finally:
        if cur:
            cur.close()
        if conn and conn.is_connected():
            conn.close()


class ReminderDialog(QDialog):
    def __init__(self, parent, user_id):
        super().__init__(parent)
        self.user_id = user_id
        self.setWindowTitle("Новое напоминание")
        self.resize(450, 180)
        form = QFormLayout(self)
        self.deadline_combo = QComboBox()
        self._load_deadlines()
        self.when_edit = QDateTimeEdit()
        self.when_edit.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.when_edit.setCalendarPopup(True)
        self.when_edit.setDateTime(QDateTime.currentDateTime().addDays(1))
        form.addRow("Дедлайн:", self.deadline_combo)
        form.addRow("Напомнить:", self.when_edit)
        row = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        row.addWidget(save_btn)
        row.addWidget(cancel_btn)
        form.addRow(row)

    def _load_deadlines(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT d.id, d.date, d.type, c.title, c.id
                       FROM deadline d
                       JOIN conference c ON d.conference_id=c.id
                       WHERE d.is_deleted=0 AND c.is_deleted=0
                       ORDER BY d.date""")
        for did, ddate, dtype, ctitle, cid in cur.fetchall():
            self.deadline_combo.addItem(f"{ddate} — {dtype} — {ctitle}", (did, cid))
        cur.close()
        conn.close()

    def _save(self):
        data = self.deadline_combo.currentData()
        if not data:
            QMessageBox.warning(self, "Ошибка", "Нет доступных дедлайнов.")
            return
        did, cid = data
        when = self.when_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""INSERT INTO reminder
                       (user_account_id, conference_id, deadline_id, remind_at, sent)
                       VALUES (%s, %s, %s, %s, 0)""",
                    (self.user_id, cid, did, when))
        conn.commit()
        cur.close()
        conn.close()
        QMessageBox.information(self, "Готово", "Напоминание создано.")
        self.accept()


class RemindersWindow(QDialog):
    def __init__(self, parent, user_id):
        super().__init__(parent)
        self.user_id = user_id
        self.setWindowTitle("Напоминания")
        self.resize(850, 500)
        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        self.my_table = QTableWidget()
        self.my_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tabs.addTab(self.my_table, "Мои напоминания")
        self.dead_table = QTableWidget()
        self.dead_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tabs.addTab(self.dead_table, "Приближающиеся дедлайны")
        layout.addWidget(tabs)
        row = QHBoxLayout()
        add_btn = QPushButton("Добавить напоминание")
        add_btn.clicked.connect(self._add)
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self._refresh)
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        row.addWidget(add_btn)
        row.addWidget(refresh_btn)
        row.addStretch()
        row.addWidget(close_btn)
        layout.addLayout(row)
        self._refresh()

    def _add(self):
        dlg = ReminderDialog(self, self.user_id)
        dlg.exec()
        self._refresh()

    def _fill(self, table, rows, headers):
        table.clear()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
        table.resizeColumnsToContents()

    def _refresh(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT r.id, c.title, d.date, d.type, r.remind_at, r.sent
                       FROM reminder r
                       LEFT JOIN deadline d ON r.deadline_id=d.id
                       LEFT JOIN conference c ON r.conference_id=c.id
                       WHERE r.user_account_id=%s ORDER BY r.remind_at""", (self.user_id,))
        my = cur.fetchall()
        cur.execute("""SELECT d.date, d.type, c.title
                       FROM deadline d
                       JOIN conference c ON d.conference_id=c.id
                       WHERE d.date >= CURDATE() AND d.is_deleted=0 AND c.is_deleted=0
                       ORDER BY d.date LIMIT 50""")
        dead = cur.fetchall()
        cur.close()
        conn.close()
        my = [(r[0], r[1], r[2], r[3], r[4], "Да" if r[5] else "Нет") for r in my]
        self._fill(self.my_table, my, ["ID", "Конференция", "Дата дедлайна", "Тип", "Напомнить", "Отправлено"])
        self._fill(self.dead_table, dead, ["Дата", "Тип", "Конференция"])
