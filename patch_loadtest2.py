src = open('load_test.py', encoding='utf-8').read()

old = '''    cur.execute("SELECT id FROM university LIMIT 1")
    uid = cur.fetchone()[0]
'''
new = '''    cur.execute("SELECT id FROM university LIMIT 1")
    uid = cur.fetchone()[0]
    cur.execute("SELECT DISTINCT status FROM participant WHERE status IS NOT NULL")
    allowed = [r[0] for r in cur.fetchall()] or ["студент"]
'''
assert old in src
src = src.replace(old, new, 1)

old = '("Нагрузочный", "Краш", email, uid, "студент"))'
new = '("Нагрузочный", "Краш", email, uid, allowed[0]))'
assert old in src
src = src.replace(old, new, 1)

old = 'cur.execute("UPDATE participant SET status=%s WHERE id=%s", ("аспирант", pid))'
new = 'cur.execute("UPDATE participant SET status=%s WHERE id=%s", (allowed[-1], pid))'
assert old in src
src = src.replace(old, new, 1)

open('load_test.py', 'w', encoding='utf-8').write(src)
print("OK: run() исправлен")
