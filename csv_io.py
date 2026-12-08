"""Импорт и экспорт CSV."""
import csv
import re
from datetime import date


def export_csv(path, headers, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(headers)
        for row in rows:
            writer.writerow(["" if v is None else str(v) for v in row])


def read_csv_rows(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        delimiter = ";"
        if sample.count(",") > sample.count(";"):
            delimiter = ","
        reader = csv.reader(f, delimiter=delimiter)
        rows = list(reader)
    if not rows:
        raise ValueError("Файл пуст.")
    header = [h.strip() for h in rows[0]]
    data = [r for r in rows[1:] if any((c or "").strip() for c in r)]
    return header, data


def validate_field(field, value, cursor):
    if value is None:
        return None
    name = field["name"]
    label = field["label"]
    text = str(value)

    if "ref" in field:
        ref = field["ref"]
        if text.isdigit():
            q = f"SELECT {ref['id_col']} FROM {ref['table']} WHERE {ref['id_col']} = %s"
            cursor.execute(q, (int(text),))
            if cursor.fetchone():
                return int(text)
            raise ValueError(f"Поле «{label}»: ID={text} не найден.")
        q = f"SELECT {ref['id_col']} FROM {ref['table']} WHERE {ref['label_col']} = %s"
        if ref.get("where"):
            q += " AND " + ref["where"]
        cursor.execute(q, (text,))
        rows = cursor.fetchall()
        if len(rows) == 1:
            return rows[0][0]
        if len(rows) > 1:
            raise ValueError(f"Поле «{label}»: несколько совпадений '{text}', укажите ID.")
        raise ValueError(f"Поле «{label}»: '{text}' не найдено.")

    if "options" in field:
        if text not in [str(o) for o in field["options"]]:
            raise ValueError(f"Поле «{label}»: недопустимое значение '{text}'.")
        return text

    if name == "email" or "email" in label.lower():
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", text):
            raise ValueError(f"Поле «{label}»: некорректный email.")
        return text

    if "ГГГГ-ММ-ДД" in label:
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            raise ValueError(f"Поле «{label}»: укажите дату ГГГГ-ММ-ДД.")

    if name.endswith("_id"):
        try:
            return int(text)
        except ValueError:
            raise ValueError(f"Поле «{label}»: ожидается число.")

    return text


def import_csv(config, path):
    from database import get_connection
    import mysql.connector

    header, data = read_csv_rows(path)

    field_by_header = {}
    for field in config["fields"]:
        field_by_header[field["name"].lower()] = field
        field_by_header[field["label"].lower()] = field

    mapped = [field_by_header.get(h.lower()) for h in header]

    present = {f["name"] for f in mapped if f}
    missing = [f["label"] for f in config["fields"]
               if f.get("required") and f["name"] not in present]
    if missing:
        raise ValueError("Нет обязательных столбцов: " + ", ".join(missing))

    errors = []
    parsed = []

    conn = get_connection()
    cursor = conn.cursor()
    try:
        for line_no, row in enumerate(data, start=2):
            if len(row) < len(mapped):
                row = row + [""] * (len(mapped) - len(row))
            values = {}
            row_err = []
            for field, cell in zip(mapped, row):
                if not field:
                    continue
                text = (cell or "").strip()
                value = text if text else None
                try:
                    value = validate_field(field, value, cursor)
                except ValueError as e:
                    row_err.append(str(e))
                values[field["name"]] = value

            for field in config["fields"]:
                if field.get("required") and values.get(field["name"]) is None:
                    row_err.append(f"Поле «{field['label']}» обязательно.")

            if config.get("soft_delete") and config["soft_delete"] not in values:
                values[config["soft_delete"]] = 0

            if row_err:
                errors.append(f"Строка {line_no}: " + "; ".join(row_err))
            else:
                parsed.append((line_no, values))

        if errors:
            return {"total": len(data), "inserted": 0, "errors": errors}

        inserted = 0
        for line_no, values in parsed:
            fields = list(values.keys())
            placeholders = ", ".join(["%s"] * len(fields))
            query = (f"INSERT INTO {config['table']} ({', '.join(fields)}) "
                     f"VALUES ({placeholders})")
            try:
                cursor.execute(query, [values[f] for f in fields])
                inserted += 1
            except mysql.connector.Error as e:
                conn.rollback()
                return {"total": len(data), "inserted": 0,
                        "errors": [f"Строка {line_no}: ошибка БД: {e}"]}
        conn.commit()
        return {"total": len(data), "inserted": inserted, "errors": []}
    finally:
        cursor.close()
        conn.close()
