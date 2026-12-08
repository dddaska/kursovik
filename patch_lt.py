src = open('load_test.py', encoding='utf-8').read()
old = "    q += f\" ORDER BY {cfg['list_alias']}.{cfg['pk']}\"\n    return q, params"
new = "    q += f\" ORDER BY {cfg['list_alias']}.{cfg['pk']}\"\n    q += \" LIMIT 100\"\n    return q, params"
assert old in src, "anchor lt"
src = src.replace(old, new, 1)
open('load_test.py', 'w', encoding='utf-8').write(src)
print("OK: замеры с LIMIT")
