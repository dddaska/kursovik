src = open('main.py', encoding='utf-8').read()

old = "from admin_panel import AdminPanelWindow\n"
new = old + "from participant_card import ParticipantCardWindow\nfrom reminders import RemindersWindow, check_upcoming_deadlines\n"
assert old in src
src = src.replace(old, new, 1)

old = "        self.user_role = user_role\n"
new = old + "        self.user_id = self._fetch_user_id()\n"
assert old in src
src = src.replace(old, new, 1)

old = "        self.admin_btn.clicked.connect(self._open_admin)\n"
new = old + "        self.card_btn = QPushButton(\"Карточка участника\")\n        self.card_btn.clicked.connect(self._open_card)\n        self.card_btn.setVisible(False)\n"
assert old in src
src = src.replace(old, new, 1)

old = "                    self.external_btn, self.admin_btn):\n            buttons.addWidget(btn)"
new = "                    self.external_btn, self.admin_btn, self.card_btn):\n            buttons.addWidget(btn)"
assert old in src
src = src.replace(old, new, 1)

old = "        side_layout.addStretch()\n        root.addWidget(sidebar)"
new = "        rem_btn = QPushButton(\"Напоминания\")\n        rem_btn.clicked.connect(self._open_reminders)\n        side_layout.addWidget(rem_btn)\n        side_layout.addStretch()\n        root.addWidget(sidebar)"
assert old in src
src = src.replace(old, new, 1)

old = "        self.heading.setText(self.current_config['title'])\n"
new = old + "        self.card_btn.setVisible(key == 'participant')\n"
assert old in src
src = src.replace(old, new, 1)

old = "    def _open_admin(self):\n        dialog = AdminPanelWindow(self, self.user_login)\n        dialog.exec()\n"
new = old + """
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

    def _open_card(self):
        if self.selected_pk is None:
            QMessageBox.information(self, "Выбор", "Выберите участника в таблице.")
            return
        dialog = ParticipantCardWindow(self, self.selected_pk)
        dialog.exec()

    def _open_reminders(self):
        dialog = RemindersWindow(self, self.user_id)
        dialog.exec()
"""
assert old in src
src = src.replace(old, new, 1)

old = "        window.show()\n        sys.exit(app.exec())"
new = "        window.show()\n        check_upcoming_deadlines(window)\n        sys.exit(app.exec())"
assert old in src
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: этап 7 применён")
