"""Административная панель: пользователи, аудит, настройки, кеш."""
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QTableWidget,
    QTableWidgetItem, QPushButton, QMessageBox, QFormLayout, QLineEdit, QLabel,
    QComboBox, QCheckBox, QDialogButtonBox, QInputDialog
)
from database import get_connection
from password_hash import hash_password
import backup_manager


class UserDialog(QDialog):
    def __init__(self, parent, user=None):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("Новый пользователь" if not user else "Редактирование пользователя")
        self.resize(420, 280)
        form = QFormLayout(self)
        self.login_input = QLineEdit()
        self.email_input = QLineEdit()
        self.role_combo = QComboBox()
        self._load_roles()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.active_check = QCheckBox("Активен")
        self.active_check.setChecked(True)
        if user:
            self.login_input.setText(user['login'])
            self.login_input.setReadOnly(True)
            self.email_input.setText(user['email'])
            idx = self.role_combo.findData(user['role_id'])
            if idx >= 0:
                self.role_combo.setCurrentIndex(idx)
            self.active_check.setChecked(bool(user['is_active']))
            self.password_input.setPlaceholderText("Новый пароль (пусто = не менять)")
        else:
            self.password_input.setPlaceholderText("Пароль (обязательно)")
        form.addRow("Логин:", self.login_input)
        form.addRow("Email:", self.email_input)
        form.addRow("Роль:", self.role_combo)
        form.addRow("Пароль:", self.password_input)
        form.addRow(self.active_check)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _load_roles(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM role ORDER BY id")
        for rid, name in cur.fetchall():
            self.role_combo.addItem(name, rid)
        cur.close()
        conn.close()

    def _save(self):
        login = self.login_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text()
        role_id = self.role_combo.currentData()
        active = 1 if self.active_check.isChecked() else 0
        if not self.user and (not login or not password):
            QMessageBox.warning(self, "Ошибка", "Логин и пароль обязательны.")
            return
        if not email or '@' not in email:
            QMessageBox.warning(self, "Ошибка", "Некорректный email.")
            return
        conn = get_connection()
        cur = conn.cursor()
        try:
            if self.user:
                if password:
                    cur.execute("UPDATE user_account SET email=%s, role_id=%s, is_active=%s, password_hash=%s WHERE id=%s",
                                (email, role_id, active, hash_password(password), self.user['id']))
                else:
                    cur.execute("UPDATE user_account SET email=%s, role_id=%s, is_active=%s WHERE id=%s",
                                (email, role_id, active, self.user['id']))
                msg = "Пользователь обновлён."
            else:
                cur.execute("SELECT id FROM user_account WHERE login=%s", (login,))
                if cur.fetchone():
                    QMessageBox.warning(self, "Ошибка", "Логин уже существует.")
                    return
                cur.execute("INSERT INTO user_account (login, password_hash, email, role_id, is_active) VALUES (%s,%s,%s,%s,%s)",
                            (login, hash_password(password), email, role_id, active))
                msg = "Пользователь создан."
            conn.commit()
            QMessageBox.information(self, "Готово", msg)
            self.accept()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка БД", str(e))
        finally:
            cur.close()
            conn.close()


class AdminPanelWindow(QDialog):
    def __init__(self, parent, current_login):
        super().__init__(parent)
        self.current_login = current_login
        self.setWindowTitle("Административная панель")
        self.resize(900, 600)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._dashboard_tab(), "Дашборд")
        self.tabs.addTab(self._users_tab(), "Пользователи")
        self.tabs.addTab(self._audit_tab(), "Журнал аудита")
        self.tabs.addTab(self._settings_tab(), "Настройки")
        self.tabs.addTab(self._cache_tab(), "Кеш API")
        layout.addWidget(self.tabs)
        bottom = QHBoxLayout()
        backup_btn = QPushButton("Создать резервную копию")
        backup_btn.clicked.connect(self._create_backup)
        bottom.addWidget(backup_btn)
        bottom.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        layout.addLayout(bottom)
        self._refresh_users()
        self._refresh_audit()
        self._refresh_settings()
        self._refresh_cache()
        self._refresh_dashboard()

    def _users_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.users_table = QTableWidget()
        self.users_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.users_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.users_table)
        row = QHBoxLayout()
        for text, slot in [("Добавить", self._add_user), ("Изменить", self._edit_user),
                           ("Блок/Разблок", self._toggle_active), ("Сброс пароля", self._reset_password),
                           ("Обновить", self._refresh_users)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        return w

    def _refresh_users(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT u.id, u.login, u.email, r.name, u.is_active
                       FROM user_account u LEFT JOIN role r ON u.role_id=r.id ORDER BY u.id""")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        self.users_table.clear()
        self.users_table.setColumnCount(5)
        self.users_table.setHorizontalHeaderLabels(["ID", "Логин", "Email", "Роль", "Активен"])
        self.users_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                if c == 4:
                    val = "Да" if val else "Нет"
                self.users_table.setItem(r, c, QTableWidgetItem(str(val)))
        self.users_table.resizeColumnsToContents()

    def _selected_user(self):
        rows = self.users_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "Выбор", "Выберите пользователя.")
            return None
        login = self.users_table.item(rows[0].row(), 1).text()
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM user_account WHERE login=%s", (login,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        return user

    def _add_user(self):
        dlg = UserDialog(self)
        dlg.exec()
        self._refresh_users()

    def _edit_user(self):
        user = self._selected_user()
        if user:
            dlg = UserDialog(self, user)
            dlg.exec()
            self._refresh_users()

    def _toggle_active(self):
        user = self._selected_user()
        if not user:
            return
        if user['login'] == self.current_login:
            QMessageBox.warning(self, "Ошибка", "Нельзя заблокировать самого себя.")
            return
        new = 0 if user['is_active'] else 1
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE user_account SET is_active=%s WHERE id=%s", (new, user['id']))
        conn.commit()
        cur.close()
        conn.close()
        QMessageBox.information(self, "Готово", "Пользователь активен." if new else "Пользователь заблокирован.")
        self._refresh_users()

    def _reset_password(self):
        user = self._selected_user()
        if not user:
            return
        password, ok = QInputDialog.getText(self, "Сброс пароля",
                                            f"Новый пароль для {user['login']}:",
                                            QLineEdit.EchoMode.Password)
        if not ok or not password:
            return
        if len(password) < 6:
            QMessageBox.warning(self, "Ошибка", "Пароль слишком короткий (мин. 6).")
            return
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE user_account SET password_hash=%s WHERE id=%s",
                    (hash_password(password), user['id']))
        conn.commit()
        cur.close()
        conn.close()
        QMessageBox.information(self, "Готово", "Пароль сброшен.")

    def _audit_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.audit_table = QTableWidget()
        self.audit_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.audit_table)
        row = QHBoxLayout()
        b = QPushButton("Обновить")
        b.clicked.connect(self._refresh_audit)
        row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        return w

    def _refresh_audit(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT a.id, u.login, a.action, a.record_id, a.created_at
                       FROM audit_log a LEFT JOIN user_account u ON a.user_account_id=u.id
                       ORDER BY a.id DESC LIMIT 200""")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        self.audit_table.clear()
        self.audit_table.setColumnCount(5)
        self.audit_table.setHorizontalHeaderLabels(["ID", "Пользователь", "Действие", "Запись", "Время"])
        self.audit_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.audit_table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
        self.audit_table.resizeColumnsToContents()

    def _settings_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.settings_table = QTableWidget()
        self.settings_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.settings_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.settings_table)
        row = QHBoxLayout()
        for text, slot in [("Изменить значение", self._edit_setting), ("Обновить", self._refresh_settings)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        return w

    def _refresh_settings(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, key_name, value, description FROM setting ORDER BY key_name")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        self.settings_table.clear()
        self.settings_table.setColumnCount(4)
        self.settings_table.setHorizontalHeaderLabels(["ID", "Ключ", "Значение", "Описание"])
        self.settings_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.settings_table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
        self.settings_table.resizeColumnsToContents()

    def _edit_setting(self):
        rows = self.settings_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "Выбор", "Выберите настройку.")
            return
        r = rows[0].row()
        key = self.settings_table.item(r, 1).text()
        old = self.settings_table.item(r, 2).text()
        value, ok = QInputDialog.getText(self, "Изменение настройки", f"Значение для {key}:",
                                         QLineEdit.EchoMode.Normal, old)
        if not ok:
            return
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE setting SET value=%s, updated_at=%s WHERE key_name=%s",
                    (value, datetime.now(), key))
        conn.commit()
        cur.close()
        conn.close()
        QMessageBox.information(self, "Готово", "Настройка обновлена.")
        self._refresh_settings()

    def _cache_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.cache_table = QTableWidget()
        self.cache_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.cache_table)
        row = QHBoxLayout()
        for text, slot in [("Очистить кеш", self._clear_cache), ("Обновить", self._refresh_cache)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        return w

    def _refresh_cache(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT source, COUNT(*), MAX(created_at), MIN(expires_at)
                       FROM api_cache GROUP BY source""")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        self.cache_table.clear()
        self.cache_table.setColumnCount(4)
        self.cache_table.setHorizontalHeaderLabels(["Источник", "Записей", "Последнее обновление", "Истекает"])
        self.cache_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.cache_table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
        self.cache_table.resizeColumnsToContents()

    def _clear_cache(self):
        reply = QMessageBox.question(self, "Очистка кеша", "Удалить все записи кеша API?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM api_cache")
        conn.commit()
        n = cur.rowcount
        cur.close()
        conn.close()
        QMessageBox.information(self, "Готово", f"Удалено записей: {n}")
        self._refresh_cache()

    def _create_backup(self):
        try:
            path = backup_manager.create_backup()
            QMessageBox.information(self, "Резервная копия", f"Создана резервная копия:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def _dashboard_tab(self):
        from PyQt6.QtWidgets import QGridLayout
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("<b>Сводка по системе</b>"))
        self.dash_labels = {}
        grid = QGridLayout()
        cards = [("conference", "Конференции"), ("participant", "Участники"),
                 ("application", "Заявки"), ("presentation", "Доклады"),
                 ("user_account", "Пользователи"), ("api_cache", "Записей в кеше"),
                 ("audit_log", "Записей аудита")]
        for i, (key, label) in enumerate(cards):
            lab = QLabel(label + ":")
            val = QLabel("—")
            val.setStyleSheet("font-size: 20px; font-weight: bold;")
            self.dash_labels[key] = val
            grid.addWidget(lab, i // 2, (i % 2) * 2)
            grid.addWidget(val, i // 2, (i % 2) * 2 + 1)
        lay.addLayout(grid)
        btn = QPushButton("Обновить")
        btn.clicked.connect(self._refresh_dashboard)
        lay.addWidget(btn)
        lay.addStretch()
        return w

    def _refresh_dashboard(self):
        queries = {
            "conference": "SELECT COUNT(*) FROM conference WHERE is_deleted=0",
            "participant": "SELECT COUNT(*) FROM participant WHERE is_deleted=0",
            "application": "SELECT COUNT(*) FROM application WHERE is_deleted=0",
            "presentation": "SELECT COUNT(*) FROM presentation WHERE is_deleted=0",
            "user_account": "SELECT COUNT(*) FROM user_account",
            "api_cache": "SELECT COUNT(*) FROM api_cache",
            "audit_log": "SELECT COUNT(*) FROM audit_log",
        }
        conn = get_connection()
        cur = conn.cursor()
        for key, q in queries.items():
            cur.execute(q)
            self.dash_labels[key].setText(str(cur.fetchone()[0]))
        cur.close()
        conn.close()
