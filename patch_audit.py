src = open('main.py', encoding='utf-8').read()

old = '''    except Exception as e:
        print(f"Ошибка аудита: {e}")


class RecordDialog(QDialog):'''
new = '''    except Exception as e:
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


class RecordDialog(QDialog):'''
assert old in src
src = src.replace(old, new, 1)

old = '''        else:
            QMessageBox.information(self, "Импорт", f"Добавлено записей: {result['inserted']}")'''
new = '''        else:
            write_audit_standalone(self.user_login, 'IMPORT_CSV', cfg['table'], None, f"rows={result['inserted']}")
            QMessageBox.information(self, "Импорт", f"Добавлено записей: {result['inserted']}")'''
assert old in src
src = src.replace(old, new, 1)

old = r'''            csv_io.export_csv(path, headers, rows)
            QMessageBox.information(self, "Экспорт", f"Экспортировано строк: {len(rows)}\n{path}")'''
new = r'''            csv_io.export_csv(path, headers, rows)
            write_audit_standalone(self.user_login, 'EXPORT_CSV', cfg['table'], None, path)
            QMessageBox.information(self, "Экспорт", f"Экспортировано строк: {len(rows)}\n{path}")'''
assert old in src
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: аудит для CSV добавлен")
