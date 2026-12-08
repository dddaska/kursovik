"""Нагрузочное тестирование: генерация данных, замеры, очистка."""
import argparse
import random
import time
from datetime import date, timedelta

from database import get_connection

try:
    from data.tables import TABLES
except Exception:
    TABLES = []

DOMAIN = "loadtest.local"
CONF_PREFIX = "LOADTEST"

SEARCH_TERMS = {
    'participant': 'Тестов',
    'conference': CONF_PREFIX,
    'presentation': CONF_PREFIX,
    'application': 'Тестов',
    'deadline': CONF_PREFIX,
}


def _batch(cursor, sql, rows, size=1000):
    for i in range(0, len(rows), size):
        cursor.executemany(sql, rows[i:i + size])


def generate(count=10000):
    conn = get_connection()
    cur = conn.cursor()
    run_id = time.strftime("%Y%m%d%H%M%S")
    try:
        cur.execute("SELECT id FROM university ORDER BY id LIMIT 5")
        univ = [r[0] for r in cur.fetchall()]
        if not univ:
            raise RuntimeError("Нет вузов в таблице university")

        conf_rows = []
        base = date.today() + timedelta(days=60)
        for i in range(1, 21):
            s = base + timedelta(days=i * 3)
            conf_rows.append((f"{CONF_PREFIX} {run_id} Conf {i}", "Нагрузочная конференция",
                              s, s + timedelta(days=2), "Сыктывкар",
                              random.choice(univ), None, 0))
        _batch(cur, """INSERT INTO conference (title, description, start_date, end_date,
                   location, organizer_university_id, website, is_deleted)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""", conf_rows)
        conn.commit()
        cur.execute("SELECT id FROM conference WHERE title LIKE %s", (f"{CONF_PREFIX} {run_id}%",))
        conf_ids = [r[0] for r in cur.fetchall()]

        cur.execute("SELECT DISTINCT status FROM participant WHERE status IS NOT NULL")
        statuses = [r[0] for r in cur.fetchall()] or ["студент", "преподаватель"]
        cur.execute("SELECT DISTINCT status FROM presentation WHERE status IS NOT NULL")
        pr_statuses = [r[0] for r in cur.fetchall()] or ["принят"]
        cur.execute("SELECT DISTINCT type FROM presentation WHERE type IS NOT NULL")
        pr_types = [r[0] for r in cur.fetchall()] or ["доклад"]
        cur.execute("SELECT DISTINCT role FROM application WHERE role IS NOT NULL")
        app_roles = [r[0] for r in cur.fetchall()] or ["докладчик"]
        cur.execute("SELECT DISTINCT status FROM application WHERE status IS NOT NULL")
        app_statuses = [r[0] for r in cur.fetchall()] or ["новая"]
        p_rows = []
        for i in range(1, count + 1):
            p_rows.append((f"Тестов_{i}", "Иван" if i % 2 else "Мария",
                           "Иванович" if i % 2 else "Ивановна",
                           f"loadtest{run_id}p{i}@{DOMAIN}",
                           random.choice(univ), random.choice(statuses), 0))
        _batch(cur, """INSERT INTO participant (last_name, first_name, middle_name,
                   email, university_id, status, is_deleted)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)""", p_rows)
        conn.commit()
        cur.execute("SELECT id FROM participant WHERE email LIKE %s", (f"loadtest{run_id}%@{DOMAIN}",))
        p_ids = [r[0] for r in cur.fetchall()]

        pr_rows = []
        for i in range(1, min(2000, count) + 1):
            pr_rows.append((f"{CONF_PREFIX} {run_id} Presentation {i}",
                            random.choice(pr_statuses),
                            random.choice(pr_types),
                            random.choice(conf_ids), p_ids[i - 1], 0))
        _batch(cur, """INSERT INTO presentation (title, status, type, conference_id,
                   author_id, is_deleted) VALUES (%s,%s,%s,%s,%s,%s)""", pr_rows)

        a_rows = []
        for i in range(count):
            a_rows.append((p_ids[i], random.choice(conf_ids),
                           date.today() - timedelta(days=random.randint(1, 300)),
                           random.choice(app_roles),
                           random.choice(app_statuses), 0))
        _batch(cur, """INSERT INTO application (participant_id, conference_id,
                   submission_date, role, status, is_deleted)
                   VALUES (%s,%s,%s,%s,%s,%s)""", a_rows)

        d_rows = []
        for i in range(1, 51):
            d_rows.append((random.choice(conf_ids),
                           date.today() + timedelta(days=random.randint(1, 120)),
                           random.choice(["подача заявок", "регистрация", "оплата"]),
                           f"{CONF_PREFIX} {run_id} deadline {i}", 0))
        _batch(cur, """INSERT INTO deadline (conference_id, date, type, description,
                   is_deleted) VALUES (%s,%s,%s,%s,%s)""", d_rows)
        conn.commit()

        print(f"[OK] Создано: участников={len(p_ids)}, конференций={len(conf_ids)}, "
              f"докладов={len(pr_rows)}, заявок={len(a_rows)}, дедлайнов={len(d_rows)}")
        print(f"run_id={run_id}")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def _measure(cur, sql, params=None):
    t0 = time.perf_counter()
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    return time.perf_counter() - t0, len(rows)


def _list_query(cfg, search=None):
    q = cfg['list_query'].strip()
    cond = []
    params = []
    if cfg.get('soft_delete'):
        cond.append(f"{cfg['list_alias']}.{cfg['soft_delete']} = 0")
    if search and cfg.get('search_cols'):
        parts = [f"{c} LIKE %s" for c in cfg['search_cols']]
        cond.append("(" + " OR ".join(parts) + ")")
        params.extend([f"%{search}%"] * len(parts))
    if cond:
        q += " WHERE " + " AND ".join(cond)
    q += f" ORDER BY {cfg['list_alias']}.{cfg['pk']}"
    q += " LIMIT 100"
    return q, params


def run():
    conn = get_connection()
    cur = conn.cursor()
    lines = ["Отчёт нагрузочного тестирования",
             f"Дата: {time.strftime('%Y-%m-%d %H:%M:%S')}", ""]
    for t in ['participant', 'conference', 'presentation', 'application', 'deadline']:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        lines.append(f"{t}: {cur.fetchone()[0]} записей")
    lines.append("")
    for cfg in TABLES:
        key = cfg['key']
        if key not in SEARCH_TERMS:
            continue
        q, p = _list_query(cfg)
        t1, n1 = _measure(cur, q, p)
        q2, p2 = _list_query(cfg, SEARCH_TERMS[key])
        t2, n2 = _measure(cur, q2, p2)
        status = "OK" if max(t1, t2) <= 1.0 else "SLOW"
        lines.append(f"{key}: list={t1:.3f}s rows={n1}; search={t2:.3f}s rows={n2}; {status}")
    lines.append("")
    lines.append("CRUD participant:")
    cur.execute("SELECT id FROM university LIMIT 1")
    uid = cur.fetchone()[0]
    cur.execute("SELECT DISTINCT status FROM participant WHERE status IS NOT NULL")
    allowed = [r[0] for r in cur.fetchall()] or ["студент"]
    email = f"loadtestcrud{int(time.time() * 1000)}@{DOMAIN}"
    t0 = time.perf_counter()
    cur.execute("""INSERT INTO participant (last_name, first_name, email,
                   university_id, status, is_deleted) VALUES (%s,%s,%s,%s,%s,0)""",
                ("Нагрузочный", "Краш", email, uid, allowed[0]))
    conn.commit()
    pid = cur.lastrowid
    lines.append(f"INSERT participant: {time.perf_counter() - t0:.3f}s")
    t0 = time.perf_counter()
    cur.execute("UPDATE participant SET status=%s WHERE id=%s", (allowed[-1], pid))
    conn.commit()
    lines.append(f"UPDATE participant: {time.perf_counter() - t0:.3f}s")
    t0 = time.perf_counter()
    cur.execute("SELECT * FROM participant WHERE id=%s", (pid,))
    cur.fetchone()
    lines.append(f"SELECT by id: {time.perf_counter() - t0:.3f}s")
    t0 = time.perf_counter()
    cur.execute("UPDATE participant SET is_deleted=1 WHERE id=%s", (pid,))
    conn.commit()
    lines.append(f"SOFT DELETE: {time.perf_counter() - t0:.3f}s")
    t0 = time.perf_counter()
    cur.execute("DELETE FROM participant WHERE id=%s", (pid,))
    conn.commit()
    lines.append(f"DELETE: {time.perf_counter() - t0:.3f}s")
    cur.close()
    conn.close()
    report = "\n".join(lines)
    open("loadtest_report.txt", "w", encoding="utf-8").write(report)
    print(report)
    print("\nОтчёт сохранён: loadtest_report.txt")


def cleanup():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE ca FROM coauthor ca JOIN presentation pr ON ca.presentation_id=pr.id WHERE pr.title LIKE %s", (f"{CONF_PREFIX} %",))
    cur.execute("DELETE a FROM application a JOIN participant p ON a.participant_id=p.id WHERE p.email LIKE %s", (f"loadtest%@{DOMAIN}",))
    cur.execute("DELETE pr FROM presentation pr WHERE pr.title LIKE %s", (f"{CONF_PREFIX} %",))
    cur.execute("DELETE r FROM reminder r JOIN conference c ON r.conference_id=c.id WHERE c.title LIKE %s", (f"{CONF_PREFIX} %",))
    cur.execute("DELETE d FROM deadline d JOIN conference c ON d.conference_id=c.id WHERE c.title LIKE %s", (f"{CONF_PREFIX} %",))
    cur.execute("DELETE c FROM conference c WHERE c.title LIKE %s", (f"{CONF_PREFIX} %",))
    cur.execute("DELETE p FROM participant p WHERE p.email LIKE %s", (f"loadtest%@{DOMAIN}",))
    conn.commit()
    cur.close()
    conn.close()
    print("[OK] Тестовые данные удалены.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["generate", "run", "cleanup", "all"])
    parser.add_argument("--count", type=int, default=10000)
    args = parser.parse_args()
    if args.command in ("generate", "all"):
        generate(args.count)
    if args.command in ("run", "all"):
        run()
    if args.command == "cleanup":
        cleanup()
