"""Резервное копирование базы данных в SQL-файл."""
from datetime import date, datetime, timedelta
from pathlib import Path

from database import get_connection

ROOT = Path(__file__).resolve().parent
BACKUP_DIR = ROOT / "backups" / "db"


def _literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, datetime):
        return f"'{value.strftime('%Y-%m-%d %H:%M:%S')}'"
    if isinstance(value, date):
        return f"'{value.strftime('%Y-%m-%d')}'"
    if isinstance(value, timedelta):
        total = int(value.total_seconds())
        h, rem = divmod(total, 3600)
        m, s = divmod(rem, 60)
        return f"'{h:02d}:{m:02d}:{s:02d}'"
    if isinstance(value, bytes):
        return "X'" + value.hex() + "'"
    text = str(value)
    text = text.replace("\\", "\\\\").replace("'", "\\'")
    text = text.replace("\n", "\\n").replace("\r", "\\r").replace("\0", "\\0")
    return f"'{text}'"


def create_backup(target_dir=None):
    backup_dir = Path(target_dir) if target_dir else BACKUP_DIR
    backup_dir.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT DATABASE()")
        db = cur.fetchone()[0] or "kursovik"
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = backup_dir / f"{db}_backup_{ts}.sql"
        cur.execute("SHOW TABLES")
        tables = [r[0] for r in cur.fetchall()]
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"-- Backup created: {datetime.now()}\n-- Database: {db}\n\n")
            f.write("SET NAMES utf8mb4;\nSET FOREIGN_KEY_CHECKS=0;\n\n")
            for t in tables:
                f.write(f"DROP TABLE IF EXISTS `{t}`;\n")
                cur.execute(f"SHOW CREATE TABLE `{t}`")
                ddl = cur.fetchone()[1]
                if isinstance(ddl, bytes):
                    ddl = ddl.decode("utf-8")
                f.write(ddl + ";\n\n")
                cur.execute(f"SELECT * FROM `{t}`")
                rows = cur.fetchall()
                if not rows:
                    continue
                cols = [d[0] for d in cur.description]
                collist = ", ".join(f"`{c}`" for c in cols)
                for i in range(0, len(rows), 500):
                    chunk = rows[i:i + 500]
                    values = ",\n".join("(" + ", ".join(_literal(v) for v in row) + ")" for row in chunk)
                    f.write(f"INSERT INTO `{t}` ({collist}) VALUES\n{values};\n\n")
            f.write("SET FOREIGN_KEY_CHECKS=1;\n")
        return path
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    print(create_backup())
