# Научные конференции Коми

Настольное приложение для учёта научных конференций Республики Коми:
конференции, участники, вузы, доклады, заявки, дедлайны и напоминания.

## Стек

- Python 3.10+, PyQt6 (интерфейс)
- MySQL / MariaDB (СУБД), mysql-connector-python
- Внешние API: OpenAlex, Crossref, RSS УГТУ (с кешированием)
- Безопасность: PBKDF2-HMAC-SHA256, ролевая модель (RBAC), журнал аудита

## Возможности

- Авторизация и 4 роли: admin, manager, user, guest
- CRUD для всех сущностей, мягкое удаление, поиск, пагинация
- Импорт/экспорт CSV, экспорт JSON и Excel
- Внешние данные с кешированием (TTL) и офлайн-фолбэком
- Админ-панель: пользователи, аудит, настройки, кеш, дашборд, резервные копии
- Карточка участника, напоминания, уведомление о дедлайнах при входе
- Логирование в файл с ротацией (logs/app.log)
- Нагрузочное тестирование (10 000+ записей, все операции < 1 c)

## Установка

1. Установить Python 3.10+ и MySQL/MariaDB.
2. Создать базу данных и импортировать дамп:
   mysql -u root -p -e "CREATE DATABASE kursovik CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   mysql -u root -p kursovik < dump.sql
3. Скопировать .env.example в .env и указать параметры подключения.
4. Установить зависимости: pip install -r requirements.txt
5. Установить пароли: python set_passwords.py
6. Запустить: python main.py

## Тестовые учётные записи

| Логин   | Пароль     | Роль    |
|---------|------------|---------|
| admin   | admin123   | admin   |
| petrova | petrova2026| manager |
| ivanov  | ivanov2026 | user    |
| guest   | guest2026  | guest   |

## Служебные скрипты

- load_test.py generate|run|cleanup — нагрузочное тестирование
- backup_manager.py — резервная копия БД в backups/db/
- set_passwords.py — установка паролей пользователей
