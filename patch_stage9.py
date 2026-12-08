src = open('main.py', encoding='utf-8').read()

old = "import csv_io\n"
new = "import csv_io\nimport export_helpers\nfrom app_logger import log_info, log_error, log_exception\nfrom toast import show_toast\n"
assert old in src, "a1"
src = src.replace(old, new, 1)

old = '''    def export_csv_current(self):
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
            QMessageBox.information(self, "Экспорт", "Нет данных для экспорта.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт CSV", f"{cfg['table']}_export.csv", "CSV-файлы (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            csv_io.export_csv(path, headers, rows)
            write_audit_standalone(self.user_login, 'EXPORT_CSV', cfg['table'], None, path)
            QMessageBox.information(self, "Экспорт", f"Экспортировано строк: {len(rows)}\\n{path}")
        except OSError as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))'''
new = '''    def export_csv_current(self):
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
            QMessageBox.critical(self, "Ошибка экспорта", str(e))'''
assert old in src, "a2"
src = src.replace(old, new, 1)

old = '''        if result["errors"]:
            QMessageBox.warning(self, "Импорт с ошибками", "\\n".join(result["errors"][:15]))
        else:
            write_audit_standalone(self.user_login, 'IMPORT_CSV', cfg['table'], None, f"rows={result['inserted']}")
            QMessageBox.information(self, "Импорт", f"Добавлено записей: {result['inserted']}")'''
new = '''        if result["errors"]:
            log_error(f"Импорт {cfg['table']}: {result['errors'][:5]}")
            QMessageBox.warning(self, "Импорт с ошибками", "\\n".join(result["errors"][:15]))
        else:
            write_audit_standalone(self.user_login, 'IMPORT_CSV', cfg['table'], None, f"rows={result['inserted']}")
            log_info(f"Импорт {cfg['table']}: {result['inserted']} строк")
            show_toast(self, f"Добавлено записей: {result['inserted']}", "success")'''
assert old in src, "a3"
src = src.replace(old, new, 1)

for old, new in [
    ('            QMessageBox.information(self, "Готово", msg)\n',
     '            show_toast(self, msg, "success")\n'),
    ('            QMessageBox.information(self, "Готово", "Запись удалена")\n',
     '            show_toast(self, "Запись удалена", "success")\n'),
    ('            QMessageBox.information(self, "Готово", "Запись восстановлена")\n',
     '            show_toast(self, "Запись восстановлена", "success")\n'),
]:
    assert old in src, "toast"
    src = src.replace(old, new, 1)

old = '''        else:
            QMessageBox.critical(self, "Ошибка", message)'''
new = '''        else:
            log_error(f"Ошибка входа: login={login}: {message}")
            QMessageBox.critical(self, "Ошибка", message)'''
assert old in src, "a4"
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: main.py обновлён")

src = open('admin_panel.py', encoding='utf-8').read()

old = "        self.tabs = QTabWidget()\n"
new = old + "        self.tabs.addTab(self._dashboard_tab(), \"Дашборд\")\n"
assert old in src, "b1"
src = src.replace(old, new, 1)

old = "        self._refresh_cache()\n"
new = old + "        self._refresh_dashboard()\n"
assert old in src, "b2"
src = src.replace(old, new, 1)

old = '''        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))'''
new = old + '''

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
        conn.close()'''
assert old in src, "b3"
src = src.replace(old, new, 1)

open('admin_panel.py', 'w', encoding='utf-8').write(src)
print("OK: admin_panel.py дашборд добавлен")
