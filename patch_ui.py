src = open('main.py', encoding='utf-8').read()

old = "from PyQt6.QtCore import Qt\n"
new = old + "from PyQt6.QtGui import QShortcut, QKeySequence\n"
assert old in src, "i1"
src = src.replace(old, new, 1)

old = "import csv_io\n"
new = old + "from PyQt6.QtWidgets import QMenu\n"
assert old in src, "i2"
src = src.replace(old, new, 1)

old = "        self.heading.setStyleSheet(\"font-size: 20px; font-weight: bold;\")\n"
new = ("        role_colors = {'admin': '#b31412', 'manager': '#1a73e8',\n"
       "                       'user': '#188038', 'guest': '#5f6368'}\n"
       "        self.heading.setStyleSheet(\n"
       "            f\"font-size: 20px; font-weight: bold; \"\n"
       "            f\"color: {role_colors.get(user_role, '#202124')};\")\n")
assert old in src, "i3"
src = src.replace(old, new, 1)

old = "        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)\n"
new = old + """        self.table.setAlternatingRowColors(True)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_menu)
        self.table.cellDoubleClicked.connect(lambda r, c: self.update_record())
        self.status_bar_label = QLabel()
        self.statusBar().addPermanentWidget(self.status_bar_label)
"""
assert old in src, "i4"
src = src.replace(old, new, 1)

old = "            self.import_btn.setVisible(False)\n"
new = old + """
        QShortcut(QKeySequence("Ctrl+F"), self, activated=lambda: self.search_input.setFocus())
        QShortcut(QKeySequence("F5"), self, activated=self.refresh_table)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.refresh_table)
        QShortcut(QKeySequence("Ctrl+E"), self, activated=self.export_csv_current)
        QShortcut(QKeySequence("Ctrl+I"), self, activated=self._import_if_allowed)
        QShortcut(QKeySequence("Ctrl+P"), self, activated=self._open_card)
"""
assert old in src, "i5"
src = src.replace(old, new, 1)

old = "        if conditions:\n            query += \" WHERE \" + \" AND \".join(conditions)\n"
new = old + "        count_q = f\"SELECT COUNT(*) FROM ({query}) AS cnt\"\n"
assert old in src, "i6"
src = src.replace(old, new, 1)

old = "            cursor.execute(query, params)\n            rows = cursor.fetchall()\n"
new = old + "            cursor.execute(count_q, params)\n            total = cursor.fetchone()[0]\n"
assert old in src, "i7"
src = src.replace(old, new, 1)

old = "            self._update_page_label()\n"
new = old + """            pages = max(1, (total + self._page_size - 1) // self._page_size)
            self.status_bar_label.setText(
                f"Найдено: {total} | Стр. {self._page + 1} из {pages} | "
                f"{self.user_login} ({self.user_role})")
"""
assert old in src, "i8"
src = src.replace(old, new, 1)

old = "    def _open_card(self):"
new = """    def _import_if_allowed(self):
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

    def _open_card(self):"""
assert old in src, "i9"
src = src.replace(old, new, 1)

old = "    app = QApplication(sys.argv)\n"
new = old + "    import style\n    app.setStyleSheet(style.APP_QSS)\n"
assert old in src, "i10"
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: интерфейс обновлён")
