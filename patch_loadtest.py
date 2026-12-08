src = open('load_test.py', encoding='utf-8').read()

old = '        statuses = ["студент", "преподаватель", "аспирант", "научный сотрудник"]\n'
new = '''        cur.execute("SELECT DISTINCT status FROM participant WHERE status IS NOT NULL")
        statuses = [r[0] for r in cur.fetchall()] or ["студент", "преподаватель"]
        cur.execute("SELECT DISTINCT status FROM presentation WHERE status IS NOT NULL")
        pr_statuses = [r[0] for r in cur.fetchall()] or ["принят"]
        cur.execute("SELECT DISTINCT type FROM presentation WHERE type IS NOT NULL")
        pr_types = [r[0] for r in cur.fetchall()] or ["доклад"]
        cur.execute("SELECT DISTINCT role FROM application WHERE role IS NOT NULL")
        app_roles = [r[0] for r in cur.fetchall()] or ["докладчик"]
        cur.execute("SELECT DISTINCT status FROM application WHERE status IS NOT NULL")
        app_statuses = [r[0] for r in cur.fetchall()] or ["новая"]
'''
assert old in src
src = src.replace(old, new, 1)

for old, new in [
    ('random.choice(["принят", "на рассмотрении", "отклонён"])', 'random.choice(pr_statuses)'),
    ('random.choice(["доклад", "постер", "стенд"])', 'random.choice(pr_types)'),
    ('random.choice(["докладчик", "слушатель", "соавтор"])', 'random.choice(app_roles)'),
    ('random.choice(["новая", "принята", "отклонена"])', 'random.choice(app_statuses)'),
]:
    assert old in src
    src = src.replace(old, new)

open('load_test.py', 'w', encoding='utf-8').write(src)
print("OK: load_test.py исправлен")
