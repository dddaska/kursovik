src = open('main.py', encoding='utf-8').read()

old = 'f"{self.user_login} ({self.user_role})")\n'
new = old + """            self.prev_btn.setEnabled(self._page > 0)
            self.next_btn.setEnabled(self._page + 1 < pages)
"""
assert old in src, "w1"
src = src.replace(old, new, 1)

old = 'self.setWindowTitle(f"Научные конференции Коми — {user_login} ({user_role})")'
new = 'self.setWindowTitle(f"❄ Научные конференции Коми — {user_login} ({user_role})")'
assert old in src, "w2"
src = src.replace(old, new, 1)

open('main.py', 'w', encoding='utf-8').write(src)
print("OK: зимние правки применены")
