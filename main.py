import sys
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QFormLayout, QPushButton, QLabel, QLineEdit, QTextEdit, QComboBox,
    QTableWidget, QTableWidgetItem, QMessageBox, QHeaderView, QDialog,
    QDialogButtonBox, QScrollArea, QCheckBox, QFileDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QShortcut, QKeySequence
import mysql.connector

import csv_io
from PyQt6.QtWidgets import QMenu
import export_helpers
from app_logger import log_info, log_error, log_exception
from toast import show_toast
from external_data_window import ExternalDataWindow
from admin_panel import AdminPanelWindow
from participant_card import ParticipantCardWindow
from reminders import RemindersWindow, check_upcoming_deadlines
from password_hash import verify_password
from database import get_connection


def write_audit(cursor, user_login, action, table_name, record_id, details=""):
    try:
        cursor.execute("SELECT id FROM user_account WHERE login = %s", (user_login,))
        user_row = cursor.fetchone()
        user_id = user_row[0] if user_row else None
        cursor.execute("""
            INSERT INTO audit_log (user_account_id, action, record_id, old_value, new_value, created_at)
            VALUES (%s, %s, %s, NULL, %s, %s)
        """, (user_id, action, record_id, details, datetime.now()))
    except Exception as e:
        print(f"Ошибка аудита: {e}")


def write_audit_standalone(user_login, action, table_name, record_id, details=""):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        write_audit(cursor, user_login, action, table_name, record_id, details)
        conn.commit()
    except Exception as e:
        print(f"Ошибка аудита: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


class RecordDialog(QDialog):
    def __init__(self, parent, config, values=None):
        super().__init__(parent)
        self.config = config
        self.values = values or {}
        self.widgets = {}
        self.setWindowTitle("Добавление" if values is None else "Изменение")
        self.resize(600, 500)
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        form_widget = QWidget()
        self.form = QFormLayout(form_widget)
        scroll.setWidget(form_widget)
        outer.addWidget(scroll)
        for field in config['fields']:
            name = field['name']
            label = field['label'] + (" *" if field.get('required') else "")
            value = self.values.get(name)
            if field.get('widget') == 'text':
                widget = QTextEdit()
                widget.setMinimumHeight(75)
                widget.setPlainText("" if value is None else str(value))
            elif 'options' in field:
                widget = QComboBox()
                for option in field['options']:
                    widget.addItem(str(option), option)
                if value is not None:
                    idx = widget.findText(str(value))
                    if idx >= 0:
                        widget.setCurrentIndex(idx)
            elif 'ref' in field:
                widget = QComboBox()
                widget.addItem("— выберите —", None)
                self._load_ref(widget, field['ref'])
                if value is not None:
                    idx = widget.findData(value)
                    if idx >= 0:
                        widget.setCurrentIndex(idx)
            else:
                widget = QLineEdit()
                widget.setText("" if value is None else str(value))
            self.widgets[name] = widget
            self.form.addRow(label, widget)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)

    def _load_ref(self, widget, ref):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            query = f"SELECT {ref['id_col']}, {ref['label_col']} FROM {ref['table']}"
            if ref.get('where'):
                query += f" WHERE {ref['where']}"
            query += f" ORDER BY {ref.get('order', ref['label_col'])}"
            cursor.execute(query)
            for rid, label in cursor.fetchall():
                widget.addItem(str(label), rid)
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"Ошибка справочника: {e}")

    def validate_and_accept(self):
        try:
            self.get_values()
        except ValueError as e:
            QMessageBox.warning(self, "Ошибка", str(e))
            return
        self.accept()

    def get_values(self):
        result = {}
        for field in self.config['fields']:
            name = field['name']
            widget = self.widgets[name]
            if isinstance(widget, QTextEdit):
                value = widget.toPlainText().strip()
            elif isinstance(widget, QComboBox):
                value = widget.currentData()
                if value is None and 'options' in field:
                    value = widget.currentText()
            else:
                value = widget.text().strip()
            if field.get('required') and (value is None or str(value).strip() == ""):
                raise ValueError(f"Поле «{field['label']}» обязательно")
            if value == "":
                value = None
            result[name] = value
        return result


class MainWindow(QMainWindow):
    def __init__(self, user_login, user_role):
        super().__init__()
        self.user_login = user_login
        self.user_role = user_role
        self.user_id = self._fetch_user_id()
        self.current_config = None
        self.selected_pk = None
        self._page = 0
        self._page_size = 100
        self.setWindowTitle(f"❄ Научные конференции Коми — {user_login} ({user_role})")
        self.resize(1250, 780)
        self._build_interface()
        self.show_table('participant')

    def _build_interface(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        sidebar = QWidget()
        sidebar.setFixedWidth(200)
        side_layout = QVBoxLayout(sidebar)
        side_layout.addWidget(QLabel("<b>РАЗДЕЛЫ</b>"))
        from data.tables import TABLES
        for cfg in TABLES:
            btn = QPushButton(cfg['title'])
            btn.clicked.connect(lambda checked, key=cfg['key']: self.show_table(key))
            side_layout.addWidget(btn)
        rem_btn = QPushButton("Напоминания")
        rem_btn.clicked.connect(self._open_reminders)
        side_layout.addWidget(rem_btn)
        side_layout.addStretch()
        root.addWidget(sidebar)
        content = QVBoxLayout()
        self.heading = QLabel()
        role_colors = {'admin': '#b31412', 'manager': '#1a73e8',
                       'user': '#188038', 'guest': '#5f6368'}
        self.heading.setStyleSheet(
            f"font-size: 20px; font-weight: bold; "
            f"color: {role_colors.get(self.user_role, '#202124')};")
        content.addWidget(self.heading)
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск...")
        self.search_input.returnPressed.connect(self._search_reset)
        search_btn = QPushButton("Найти")
        search_btn.clicked.connect(self._search_reset)
        reset_btn = QPushButton("Сбросить")
        reset_btn.clicked.connect(self.reset_search)
        self.show_deleted_cb = QCheckBox("Показывать удалённые")
        self.show_deleted_cb.stateChanged.connect(self.refresh_table)
        search_row.addWidget(self.search_input)
        search_row.addWidget(search_btn)
        search_row.addWidget(reset_btn)
        search_row.addWidget(self.show_deleted_cb)
        content.addLayout(search_row)
        pag_row = QHBoxLayout()
        self.prev_btn = QPushButton("<- Назад")
        self.prev_btn.clicked.connect(self._prev_page)
        self.page_label = QLabel("Страница 1")
        self.next_btn = QPushButton("Вперёд ->")
        self.next_btn.clicked.connect(self._next_page)
        pag_row.addWidget(self.prev_btn)
        pag_row.addWidget(self.page_label)
        pag_row.addWidget(self.next_btn)
        pag_row.addStretch()
        content.addLayout(pag_row)
        self.table = QTableWidget()
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemSelectionChanged.connect(self.on_select)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.setAlternatingRowColors(True)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_menu)
        self.table.cellDoubleClicked.connect(lambda r, c: self.update_record())
        self.status_bar_label = QLabel()
        self.statusBar().addPermanentWidget(self.status_bar_label)
        content.addWidget(self.table)
        buttons = QHBoxLayout()
        self.add_btn = QPushButton("Добавить")
        self.add_btn.clicked.connect(self.add_record)
        self.edit_btn = QPushButton("Изменить")
        self.edit_btn.clicked.connect(self.update_record)
        self.del_btn = QPushButton("Удалить")
        self.del_btn.clicked.connect(self.delete_record)
        self.restore_btn = QPushButton("Восстановить")
        self.restore_btn.clicked.connect(self.restore_record)
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.refresh_table)
        self.export_btn = QPushButton("Экспорт CSV")
        self.export_btn.clicked.connect(self.export_csv_current)
        self.import_btn = QPushButton("Импорт CSV")
        self.import_btn.clicked.connect(self.import_csv_current)
        self.template_btn = QPushButton("Шаблон CSV")
        self.template_btn.clicked.connect(self.export_template)
        self.external_btn = QPushButton("Внешние данные")
        self.external_btn.clicked.connect(self._open_external)
        self.admin_btn = QPushButton("Админ-панель")
        self.admin_btn.clicked.connect(self._open_admin)
        self.card_btn = QPushButton("Карточка участника")
        self.card_btn.clicked.connect(self._open_card)
        self.card_btn.setVisible(False)
        for btn in (self.add_btn, self.edit_btn, self.del_btn, self.restore_btn,
                    refresh_btn, self.export_btn, self.import_btn, self.template_btn,
                    self.external_btn, self.admin_btn, self.card_btn):
            buttons.addWidget(btn)
        content.addLayout(buttons)
        root.addLayout(content, 1)
        if self.user_role == 'guest':
            for b in (self.add_btn, self.edit_btn, self.del_btn, self.restore_btn,
                      self.export_btn, self.import_btn, self.template_btn,
                      self.external_btn):
                b.setVisible(False)
        elif self.user_role == 'user':
            self.del_btn.setVisible(False)
            self.restore_btn.setVisible(False)
            self.import_btn.setVisible(False)

        QShortcut(QKeySequence("Ctrl+F"), self, activated=lambda: self.search_input.setFocus())
        QShortcut(QKeySequence("F5"), self, activated=self.refresh_table)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.refresh_table)
        QShortcut(QKeySequence("Ctrl+E"), self, activated=self.export_csv_current)
        QShortcut(QKeySequence("Ctrl+I"), self, activated=self._import_if_allowed)
        QShortcut(QKeySequence("Ctrl+P"), self, activated=self._open_card)

        if self.user_role != 'admin':
            self.admin_btn.setVisible(False)

    def _open_external(self):
        dialog = ExternalDataWindow(self)
        dialog.exec()

    def _open_admin(self):
        dialog = AdminPanelWindow(self, self.user_login)
        dialog.exec()

    def _fetch_user_id(self):
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("SELECT id FROM user_account WHERE login=%s", (self.user_login,))
            row = cur.fetchone()
            cur.close()
            conn.close()
            return row[0] if row else None
        except Exception:
            return None

    def _import_if_allowed(self):
        if self.import_btn.isVisible():
            self.import_csv_current()

    def _table_menu(self, pos):
        menu = QMenu(self)
        act_edit = menu.addAction("Изменить")
        act_edit.triggered.connect(self.update_record)
        act_del = menu.addAction("Удалить")
        act_del.triggered.connect(self.delete_record)
        act_res = menu.addAction("Восстановить")
        act_res.triggered.connect(self.restore_record)
        act_card = menu.addAction("Карточка участника")
        act_card.triggered.connect(self._open_card)
        act_edit.setVisible(self.edit_btn.isVisible())
        act_del.setVisible(self.del_btn.isVisible())
        act_res.setVisible(self.restore_btn.isVisible())
        act_card.setVisible(self.card_btn.isVisible())
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _open_card(self):
        if self.selected_pk is None:
            QMessageBox.information(self, "Выбор", "Выберите участника в таблице.")
            return
        dialog = ParticipantCardWindow(self, self.selected_pk)
        dialog.exec()

    def _open_reminders(self):
        dialog = RemindersWindow(self, self.user_id)
        dialog.exec()

    def _search_reset(self):
        self._page = 0
        self.refresh_table()

    def _prev_page(self):
        if self._page > 0:
            self._page -= 1
            self.refresh_table()

    def _next_page(self):
        self._page += 1
        self.refresh_table()

    def _update_page_label(self):
        self.page_label.setText(f"Страница {self._page + 1}")

    def show_table(self, key):
        from data.tables import TABLES
        self.current_config = next(c for c in TABLES if c['key'] == key)
        self.selected_pk = None
        self.heading.setText(self.current_config['title'])
        self.card_btn.setVisible(key == 'participant')
        self._page = 0
        self.search_input.clear()
        self.refresh_table()

    def reset_search(self):
        self.search_input.clear()
        self._page = 0
        self.refresh_table()

    def refresh_table(self):
        if not self.current_config:
            return
        cfg = self.current_config
        query = cfg['list_query'].strip()
        conditions = []
        params = []
        if cfg.get('soft_delete') and not self.show_deleted_cb.isChecked():
            conditions.append(f"{cfg['list_alias']}.{cfg['soft_delete']} = 0")
        search = self.search_input.text().strip()
        if search and cfg.get('search_cols'):
            parts = [f"{col} LIKE %s" for col in cfg['search_cols']]
            conditions.append("(" + " OR ".join(parts) + ")")
            params.extend([f"%{search}%"] * len(parts))
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        count_q = f"SELECT COUNT(*) FROM ({query}) AS cnt"
        query += f" ORDER BY {cfg['list_alias']}.{cfg['pk']}"
        offset = self._page * self._page_size
        query += f" LIMIT {self._page_size} OFFSET {offset}"
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            cursor.execute(count_q, params)
            total = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            cols = cfg['columns']
            self.table.clear()
            self.table.setColumnCount(len(cols))
            self.table.setRowCount(len(rows))
            self.table.setHorizontalHeaderLabels([c[1] for c in cols])
            for row_idx, row in enumerate(rows):
                for col_idx, value in enumerate(row):
                    item = QTableWidgetItem("" if value is None else str(value))
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.table.setItem(row_idx, col_idx, item)
            self.table.resizeColumnsToContents()
            self._update_page_label()
            pages = max(1, (total + self._page_size - 1) // self._page_size)
            self.status_bar_label.setText(
                f"Найдено: {total} | Стр. {self._page + 1} из {pages} | "
                f"{self.user_login} ({self.user_role})")
            self.prev_btn.setEnabled(self._page > 0)
            self.next_btn.setEnabled(self._page + 1 < pages)
        except mysql.connector.Error as e:
            QMessageBox.critical(self, "Ошибка БД", str(e))

    def on_select(self):
        selected = self.table.selectedItems()
        if not selected:
            self.selected_pk = None
            return
        row = self.table.currentRow()
        first_item = self.table.item(row, 0)
        if first_item:
            try:
                self.selected_pk = int(first_item.text())
            except ValueError:
                self.selected_pk = None

    def add_record(self):
        try:
            dialog = RecordDialog(self, self.current_config)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            return
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._save_record(dialog.get_values())

    def update_record(self):
        if self.selected_pk is None:
            QMessageBox.information(self, "Выбор", "Выберите запись")
            return
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(f"SELECT * FROM {self.current_config['table']} WHERE {self.current_config['pk']} = %s", (self.selected_pk,))
            values = cursor.fetchone()
            cursor.close()
            conn.close()
            if values:
                dialog = RecordDialog(self, self.current_config, values)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self._save_record(dialog.get_values(), self.selected_pk)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def _save_record(self, values, record_id=None):
        cfg = self.current_config
        fields = list(values.keys())
        try:
            conn = get_connection()
            cursor = conn.cursor()
            if record_id is None:
                placeholders = ", ".join(["%s"] * len(fields))
                query = f"INSERT INTO {cfg['table']} ({', '.join(fields)}) VALUES ({placeholders})"
                cursor.execute(query, [values[f] for f in fields])
                new_id = cursor.lastrowid
                write_audit(cursor, self.user_login, 'INSERT', cfg['table'], new_id, str(values))
                msg = "Запись добавлена"
            else:
                set_clause = ", ".join([f"{f} = %s" for f in fields])
                query = f"UPDATE {cfg['table']} SET {set_clause} WHERE {cfg['pk']} = %s"
                cursor.execute(query, [values[f] for f in fields] + [record_id])
                write_audit(cursor, self.user_login, 'UPDATE', cfg['table'], record_id, str(values))
                msg = "Изменения сохранены"
            conn.commit()
            cursor.close()
            conn.close()
            show_toast(self, msg, "success")
            self.refresh_table()
        except mysql.connector.Error as e:
            QMessageBox.critical(self, "Ошибка БД", str(e))

    def delete_record(self):
        if self.selected_pk is None:
            QMessageBox.information(self, "Выбор", "Выберите запись")
            return
        cfg = self.current_config
        if cfg.get('soft_delete'):
            if QMessageBox.question(self, "Подтверждение", "Пометить как удалённую?") != QMessageBox.StandardButton.Yes:
                return
            query = f"UPDATE {cfg['table']} SET {cfg['soft_delete']} = 1 WHERE {cfg['pk']} = %s"
            action = 'SOFT_DELETE'
        else:
            if QMessageBox.question(self, "Подтверждение", "Удалить безвозвратно?") != QMessageBox.StandardButton.Yes:
                return
            query = f"DELETE FROM {cfg['table']} WHERE {cfg['pk']} = %s"
            action = 'DELETE'
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(query, (self.selected_pk,))
            write_audit(cursor, self.user_login, action, cfg['table'], self.selected_pk)
            conn.commit()
            cursor.close()
            conn.close()
            show_toast(self, "Запись удалена", "success")
            self.refresh_table()
        except mysql.connector.Error as e:
            QMessageBox.critical(self, "Ошибка БД", str(e))

    def restore_record(self):
        if self.selected_pk is None:
            QMessageBox.information(self, "Выбор", "Выберите запись")
            return
        cfg = self.current_config
        if not cfg.get('soft_delete'):
            return
        query = f"UPDATE {cfg['table']} SET {cfg['soft_delete']} = 0 WHERE {cfg['pk']} = %s"
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(query, (self.selected_pk,))
            write_audit(cursor, self.user_login, 'RESTORE', cfg['table'], self.selected_pk)
            conn.commit()
            cursor.close()
            conn.close()
            show_toast(self, "Запись восстановлена", "success")
            self.refresh_table()
        except mysql.connector.Error as e:
            QMessageBox.critical(self, "Ошибка БД", str(e))

    def export_csv_current(self):
        cfg = self.current_config
        headers = [c[1] for c in cfg['columns']]
        rows = []
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                row.append(item.text() if item else "")
            rows.append(row)
        if not rows:
            show_toast(self, "Нет данных для экспорта", "warning")
            return
        from PyQt6.QtWidgets import QInputDialog
        formats = ["CSV", "JSON", "Excel (.xlsx)"]
        choice, ok = QInputDialog.getItem(self, "Формат экспорта",
                                          "Выберите формат:", formats, 0, False)
        if not ok:
            return
        ext_map = {"CSV": ".csv", "JSON": ".json", "Excel (.xlsx)": ".xlsx"}
        filt_map = {"CSV": "CSV-файлы (*.csv)", "JSON": "JSON-файлы (*.json)",
                    "Excel (.xlsx)": "Excel-файлы (*.xlsx)"}
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт",
                                              f"{cfg['table']}_export{ext_map[choice]}",
                                              filt_map[choice])
        if not path:
            return
        if not path.lower().endswith(ext_map[choice]):
            path += ext_map[choice]
        try:
            if choice == "CSV":
                csv_io.export_csv(path, headers, rows)
            elif choice == "JSON":
                export_helpers.export_json(path, headers, rows)
            else:
                export_helpers.export_excel(path, headers, rows)
            write_audit_standalone(self.user_login, 'EXPORT', cfg['table'], None, f"{choice}: {path}")
            log_info(f"Экспорт {choice}: {len(rows)} строк -> {path}")
            show_toast(self, f"Экспортировано строк: {len(rows)}", "success")
        except Exception as e:
            log_exception(f"Ошибка экспорта: {e}")
            QMessageBox.critical(self, "Ошибка экспорта", str(e))

    def import_csv_current(self):
        cfg = self.current_config
        path, _ = QFileDialog.getOpenFileName(self, "Импорт CSV", "", "CSV-файлы (*.csv)")
        if not path:
            return
        try:
            result = csv_io.import_csv(cfg, path)
        except Exception as e:
            QMessageBox.critical(self, "Импорт", str(e))
            return
        if result["errors"]:
            log_error(f"Импорт {cfg['table']}: {result['errors'][:5]}")
            QMessageBox.warning(self, "Импорт с ошибками", "\n".join(result["errors"][:15]))
        else:
            write_audit_standalone(self.user_login, 'IMPORT_CSV', cfg['table'], None, f"rows={result['inserted']}")
            log_info(f"Импорт {cfg['table']}: {result['inserted']} строк")
            show_toast(self, f"Добавлено записей: {result['inserted']}", "success")
        self.refresh_table()

    def export_template(self):
        cfg = self.current_config
        headers = [f["name"] for f in cfg['fields']]
        path, _ = QFileDialog.getSaveFileName(self, "Шаблон CSV", f"{cfg['table']}_template.csv", "CSV-файлы (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            csv_io.export_csv(path, headers, [])
            QMessageBox.information(self, "Шаблон", f"Шаблон сохранён:\n{path}")
        except OSError as e:
            QMessageBox.critical(self, "Ошибка", str(e))


def check_password(login, password):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, login, password_hash, is_active, role_id FROM user_account WHERE login = %s", (login,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if not user:
            return False, "Пользователь не найден", None
        if not user['is_active']:
            return False, "Учетная запись заблокирована", None
        if verify_password(password, user['password_hash']):
            role_map = {1: 'admin', 2: 'user', 3: 'manager', 4: 'guest'}
            role = role_map.get(user['role_id'], 'user')
            conn = get_connection()
            cursor = conn.cursor()
            write_audit(cursor, login, 'LOGIN_SUCCESS', 'user_account', user['id'], f"Role: {role}")
            conn.commit()
            cursor.close()
            conn.close()
            return True, f"Добро пожаловать, {login}!", role
        return False, "Неверный пароль", None
    except Exception as e:
        return False, f"Ошибка: {e}", None


class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Вход в систему")
        self.setFixedSize(400, 200)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.login_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Логин:", self.login_input)
        form.addRow("Пароль:", self.password_input)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.check_login)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def check_login(self):
        login = self.login_input.text()
        password = self.password_input.text()
        success, message, role = check_password(login, password)
        if success:
            self.user_login = login
            self.user_role = role
            self.accept()
        else:
            log_error(f"Ошибка входа: login={login}: {message}")
            QMessageBox.critical(self, "Ошибка", message)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    import style
    app.setStyleSheet(style.APP_QSS)
    login = LoginWindow()
    if login.exec() == QDialog.DialogCode.Accepted:
        window = MainWindow(login.user_login, login.user_role)
        window.show()
        check_upcoming_deadlines(window)
        sys.exit(app.exec())
    else:
        sys.exit(0)
