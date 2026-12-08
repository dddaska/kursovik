"""Карточка участника: сведения, заявки, доклады, соавторство."""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QTabWidget, QWidget, QTableWidget,
    QTableWidgetItem, QPushButton, QHeaderView
)
from database import get_connection


class ParticipantCardWindow(QDialog):
    def __init__(self, parent, participant_id):
        super().__init__(parent)
        self.pid = participant_id
        self.setWindowTitle(f"Карточка участника № {participant_id}")
        self.resize(850, 550)
        layout = QVBoxLayout(self)

        info = self._load_info()
        if info:
            full = f"{info['last_name']} {info['first_name']} {info['middle_name'] or ''}".strip()
            header = QLabel(f"<b>{full}</b>")
            header.setStyleSheet("font-size: 16px;")
            layout.addWidget(header)
            sub = QLabel(f"Email: {info['email']}  |  Статус: {info['status']}  |  Вуз: {info['univ_name'] or '—'}")
            sub.setWordWrap(True)
            layout.addWidget(sub)

        tabs = QTabWidget()
        tabs.addTab(self._table_tab(self._load_applications(),
                    ["ID", "Конференция", "Дата подачи", "Роль", "Статус"]), "Заявки")
        tabs.addTab(self._table_tab(self._load_presentations(),
                    ["ID", "Тема", "Тип", "Статус", "Конференция"]), "Доклады")
        tabs.addTab(self._table_tab(self._load_coauthors(),
                    ["ID", "Тема", "Тип", "Статус", "Конференция"]), "Соавторство")
        layout.addWidget(tabs)

        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

    def _query(self, sql, params):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows

    def _load_info(self):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT p.*, u.name AS univ_name FROM participant p
                       LEFT JOIN university u ON p.university_id=u.id
                       WHERE p.id=%s""", (self.pid,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        return row

    def _load_applications(self):
        return self._query("""SELECT a.id, c.title, a.submission_date, a.role, a.status
                              FROM application a
                              LEFT JOIN conference c ON a.conference_id=c.id
                              WHERE a.participant_id=%s AND a.is_deleted=0
                              ORDER BY a.submission_date""", (self.pid,))

    def _load_presentations(self):
        return self._query("""SELECT p.id, p.title, p.type, p.status, c.title
                              FROM presentation p
                              LEFT JOIN conference c ON p.conference_id=c.id
                              WHERE p.author_id=%s AND p.is_deleted=0""", (self.pid,))

    def _load_coauthors(self):
        return self._query("""SELECT p.id, p.title, p.type, p.status, c.title
                              FROM coauthor co
                              JOIN presentation p ON co.presentation_id=p.id
                              LEFT JOIN conference c ON p.conference_id=c.id
                              WHERE co.participant_id=%s AND p.is_deleted=0""", (self.pid,))

    def _table_tab(self, rows, headers):
        w = QWidget()
        lay = QVBoxLayout(w)
        table = QTableWidget()
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
        table.resizeColumnsToContents()
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        if not rows:
            lay.addWidget(QLabel("Нет данных."))
        lay.addWidget(table)
        return w
