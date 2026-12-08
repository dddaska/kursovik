src = open('main.py', encoding='utf-8').read()

old = "from external_data_window import ExternalDataWindow"
new = old + "\nfrom admin_panel import AdminPanelWindow\nfrom password_hash import verify_password"
assert old in src
src = src.replace(old, new, 1)

old = "        self.external_btn.clicked.connect(self._open_external)\n"
new = old + "        self.admin_btn = QPushButton(\"Админ-панель\")\n        self.admin_btn.clicked.connect(self._open_admin)\n"
assert old in src
src = src.replace(old, new, 1)

old = "                    self.external_btn):\n            buttons.addWidget(btn)"
new = "                    self.external_btn, self.admin_btn):\n            buttons.addWidget(btn)"
assert old in src
src = src.replace(old, new, 1)

old = "            self.import_btn.setVisible(False)\n"
new = old + "\n        if self.user_role != 'admin':\n            self.admin_btn.setVisible(False)\n"
assert old in src
src = src.replace(old, new, 1)

old = "    def _open_external(self):\n        dialog = ExternalDataWindow(self)\n        dialog.exec()\n"
new = old + "\n    def _open_admin(self):\n        dialog = AdminPanelWindow(self, self.user_login)\n        dialog.exec()\n"
assert old in src
src = src.replace(old, new, 1)

old = '        if password == "123":\n'
new = "        if verify_password(password, user['password_hash']):\n"
assert old in src
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: main.py обновлён")
