src = open('admin_panel.py', encoding='utf-8').read()

old = "from password_hash import hash_password\n"
new = old + "import backup_manager\n"
assert old in src
src = src.replace(old, new, 1)

old = """        layout.addWidget(self.tabs)
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)"""
new = """        layout.addWidget(self.tabs)
        bottom = QHBoxLayout()
        backup_btn = QPushButton("Создать резервную копию")
        backup_btn.clicked.connect(self._create_backup)
        bottom.addWidget(backup_btn)
        bottom.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        layout.addLayout(bottom)"""
assert old in src
src = src.replace(old, new, 1)

old = """        QMessageBox.information(self, "Готово", f"Удалено записей: {n}")
        self._refresh_cache()"""
new = old + """

    def _create_backup(self):
        try:
            path = backup_manager.create_backup()
            QMessageBox.information(self, "Резервная копия", f"Создана резервная копия:\\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))"""
assert old in src
src = src.replace(old, new, 1)

open('admin_panel.py', 'w', encoding='utf-8').write(src)
print("OK: кнопка резервного копирования добавлена")
