# --- 1. tables.py: статусы по CHECK-ограничению ---
src = open('data/tables.py', encoding='utf-8').read()
old = "'options': ['студент', 'преподаватель', 'аспирант', 'научный сотрудник'],"
new = "'options': ['студент', 'преподаватель', 'сотрудник'],"
assert old in src
src = src.replace(old, new, 1)
open('data/tables.py', 'w', encoding='utf-8').write(src)
print("OK: tables.py статусы исправлены")

# --- 2. main.py: пагинация ---
src = open('main.py', encoding='utf-8').read()

old = "        self.selected_pk = None\n        self.setWindowTitle("
new = "        self.selected_pk = None\n        self._page = 0\n        self._page_size = 100\n        self.setWindowTitle("
assert old in src
src = src.replace(old, new, 1)

old = "        content.addLayout(search_row)\n"
new = old + """        pag_row = QHBoxLayout()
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
"""
assert old in src
src = src.replace(old, new, 1)

old = "        search_btn.clicked.connect(self.refresh_table)\n"
new = "        search_btn.clicked.connect(self._search_reset)\n"
assert old in src
src = src.replace(old, new, 1)

old = "        self.search_input.returnPressed.connect(self.refresh_table)\n"
new = "        self.search_input.returnPressed.connect(self._search_reset)\n"
assert old in src
src = src.replace(old, new, 1)

old = "    def reset_search(self):\n        self.search_input.clear()\n        self.refresh_table()\n"
new = "    def reset_search(self):\n        self.search_input.clear()\n        self._page = 0\n        self.refresh_table()\n"
assert old in src
src = src.replace(old, new, 1)

old = "        query += f\" ORDER BY {cfg['list_alias']}.{cfg['pk']}\"\n"
new = old + "        offset = self._page * self._page_size\n        query += f\" LIMIT {self._page_size} OFFSET {offset}\"\n"
assert old in src
src = src.replace(old, new, 1)

old = "            self.table.resizeColumnsToContents()\n"
new = old + "            self._update_page_label()\n"
assert old in src
src = src.replace(old, new, 1)

old = "        self.card_btn.setVisible(key == 'participant')\n"
new = old + "        self._page = 0\n"
assert old in src
src = src.replace(old, new, 1)

old = "    def show_table(self, key):"
new = """    def _search_reset(self):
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

    def show_table(self, key):"""
assert old in src
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: main.py пагинация добавлена")

# --- 3. load_test.py: замеры как в приложении (с LIMIT) ---
src = open('load_test.py', encoding='utf-8').read()
old = "    q += f\" ORDER BY {cfg['list_alias']}.{cfg['pk']}\"\n    return q, params"
new = "    q += f\" ORDER BY {cfg['list_alias']}.{cfg['pk']}\"\n    q += \" LIMIT 100\"\n    return q, params"
assert old in src
src = src.replace(old, new, 1)
open('load_test.py', 'w', encoding='utf-8').write(src)
print("OK: load_test.py замеры с LIMIT")
