"""Устанавливает реальные пароли пользователям (один раз)."""
from database import get_connection
from password_hash import hash_password

USERS = [
    ("admin", "admin123"),
    ("ivanov", "ivanov2026"),
    ("petrova", "petrova2026"),
    ("sidorov", "sidorov2026"),
    ("guest", "guest2026"),
]

conn = get_connection()
cur = conn.cursor()
for login, password in USERS:
    cur.execute("UPDATE user_account SET password_hash=%s WHERE login=%s",
                (hash_password(password), login))
    print(f"{login}: обновлено строк = {cur.rowcount}")
conn.commit()
cur.close()
conn.close()
print("Готово. Пароли установлены.")
