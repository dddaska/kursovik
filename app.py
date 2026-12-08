import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector

# ---------- Подключение к БД ----------
DB_CONFIG = {
    'host': 'localhost',
    'user': 'user1',
    'password': '123',
    'database': 'kursovik',
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def fetch_ref_options(ref):
    """Загружает варианты для выпадающего списка (внешний ключ)."""
    conn = get_connection()
    cur = conn.cursor()
    q = f"SELECT {ref['id_col']}, {ref['label_col']} FROM {ref['table']}"
    if ref.get('where'):
        q += f" WHERE {ref['where']}"
    q += f" ORDER BY {ref.get('order', ref['label_col'])}"
    cur.execute(q)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


# ==========================================================
# ОПИСАНИЕ ТАБЛИЦ
# ==========================================================
TABLES = [
    # ---------- УЧАСТНИКИ ----------
    {
        'key': 'participant',
        'title': 'Участники',
        'table': 'participant',
        'pk': 'id',
        'soft_delete': 'is_deleted',
        'has_card': True,
        'fields': [
            {'name': 'last_name',   'label': 'Фамилия',  'required': True,  'width': 28},
            {'name': 'first_name',  'label': 'Имя',      'required': True,  'width': 28},
            {'name': 'middle_name', 'label': 'Отчество', 'width': 28},
            {'name': 'email',       'label': 'Email',    'required': True,  'width': 28},
            {'name': 'university_id', 'label': 'Вуз', 'required': True, 'width': 40,
             'ref': {'table': 'university', 'id_col': 'id', 'label_col': 'name', 'order': 'name'}},
            {'name': 'status', 'label': 'Статус', 'required': True, 'width': 28,
             'options': ['студент', 'преподаватель', 'аспирант', 'научный сотрудник']},
        ],
        'list_query': """
            SELECT p.id, p.last_name, p.first_name, p.middle_name, p.email,
                   u.name AS univ_name, p.status, p.is_deleted
            FROM participant p
            LEFT JOIN university u ON p.university_id = u.id
        """,
        'list_alias': 'p',
        'columns': [
            ('id', 'ID', 50, 'center'),
            ('last_name', 'Фамилия', 130, 'w'),
            ('first_name', 'Имя', 110, 'w'),
            ('middle_name', 'Отчество', 130, 'w'),
            ('email', 'Email', 200, 'w'),
            ('univ_name', 'Вуз', 250, 'w'),
            ('status', 'Статус', 130, 'w'),
            ('is_deleted', 'Удалён', 70, 'center'),
        ],
        'search_cols': ['p.last_name', 'p.first_name', 'p.email'],
    },

    # ---------- КОНФЕРЕНЦИИ ----------
    {
        'key': 'conference',
        'title': 'Конференции',
        'table': 'conference',
        'pk': 'id',
        'soft_delete': 'is_deleted',
        'fields': [
            {'name': 'title', 'label': 'Название', 'required': True, 'width': 60, 'widget': 'text', 'height': 2},
            {'name': 'description', 'label': 'Описание', 'width': 60, 'widget': 'text', 'height': 3},
            {'name': 'start_date', 'label': 'Дата начала (ГГГГ-ММ-ДД)', 'required': True, 'width': 20},
            {'name': 'end_date', 'label': 'Дата окончания (ГГГГ-ММ-ДД)', 'required': True, 'width': 20},
            {'name': 'location', 'label': 'Место', 'width': 40},
            {'name': 'organizer_university_id', 'label': 'Вуз-организатор', 'required': True, 'width': 40,
             'ref': {'table': 'university', 'id_col': 'id', 'label_col': 'name', 'order': 'name'}},
            {'name': 'website', 'label': 'Сайт', 'width': 40},
        ],
        'list_query': """
            SELECT c.id, c.title, c.start_date, c.end_date, c.location,
                   u.name AS univ_name, c.website, c.is_deleted
            FROM conference c
            LEFT JOIN university u ON c.organizer_university_id = u.id
        """,
        'list_alias': 'c',
        'columns': [
            ('id', 'ID', 40, 'center'),
            ('title', 'Название', 300, 'w'),
            ('start_date', 'Начало', 90, 'center'),
            ('end_date', 'Конец', 90, 'center'),
            ('location', 'Место', 150, 'w'),
            ('univ_name', 'Организатор', 250, 'w'),
            ('website', 'Сайт', 180, 'w'),
            ('is_deleted', 'Удалён', 70, 'center'),
        ],
        'search_cols': ['c.title', 'c.location'],
    },

    # ---------- ВУЗЫ ----------
    {
        'key': 'university',
        'title': 'Вузы',
        'table': 'university',
        'pk': 'id',
        'fields': [
            {'name': 'name', 'label': 'Название', 'required': True, 'width': 60},
            {'name': 'city', 'label': 'Город', 'required': True, 'width': 30},
            {'name': 'website', 'label': 'Сайт', 'width': 40},
        ],
        'list_query': "SELECT id, name, city, website FROM university",
        'list_alias': 'university',
        'columns': [
            ('id', 'ID', 50, 'center'),
            ('name', 'Название', 400, 'w'),
            ('city', 'Город', 200, 'w'),
            ('website', 'Сайт', 250, 'w'),
        ],
        'search_cols': ['name', 'city'],
    },

    # ---------- ПРЕЗЕНТАЦИИ ----------
    {
        'key': 'presentation',
        'title': 'Презентации',
        'table': 'presentation',
        'pk': 'id',
        'soft_delete': 'is_deleted',
        'fields': [
            {'name': 'title', 'label': 'Тема', 'required': True, 'width': 60},
            {'name': 'status', 'label': 'Статус', 'required': True, 'width': 28,
             'options': ['принят', 'на рассмотрении', 'отклонён']},
            {'name': 'type', 'label': 'Тип', 'required': True, 'width': 28,
             'options': ['доклад', 'постер', 'стенд']},
            {'name': 'conference_id', 'label': 'Конференция', 'required': True, 'width': 50,
             'ref': {'table': 'conference', 'id_col': 'id', 'label_col': 'title',
                     'where': 'is_deleted = 0', 'order': 'title'}},
            {'name': 'author_id', 'label': 'Автор', 'required': True, 'width': 50,
             'ref': {'table': 'participant', 'id_col': 'id', 'label_col': 'last_name',
                     'where': 'is_deleted = 0', 'order': 'last_name'}},
        ],
        'list_query': """
            SELECT p.id, p.title, p.type, p.status,
                   c.title AS conf_title,
                   CONCAT(pa.last_name, ' ', pa.first_name) AS author_name,
                   p.is_deleted
            FROM presentation p
            LEFT JOIN conference c ON p.conference_id = c.id
            LEFT JOIN participant pa ON p.author_id = pa.id
        """,
        'list_alias': 'p',
        'columns': [
            ('id', 'ID', 40, 'center'),
            ('title', 'Тема', 300, 'w'),
            ('type', 'Тип', 100, 'center'),
            ('status', 'Статус', 130, 'center'),
            ('conf_title', 'Конференция', 250, 'w'),
            ('author_name', 'Автор', 200, 'w'),
            ('is_deleted', 'Удалён', 70, 'center'),
        ],
        'search_cols': ['p.title'],
    },

    # ---------- ДЕДЛАЙНЫ ----------
    {
        'key': 'deadline',
        'title': 'Дедлайны',
        'table': 'deadline',
        'pk': 'id',
        'soft_delete': 'is_deleted',
        'fields': [
            {'name': 'conference_id', 'label': 'Конференция', 'required': True, 'width': 50,
             'ref': {'table': 'conference', 'id_col': 'id', 'label_col': 'title',
                     'where': 'is_deleted = 0', 'order': 'title'}},
            {'name': 'date', 'label': 'Дата (ГГГГ-ММ-ДД)', 'required': True, 'width': 20},
            {'name': 'type', 'label': 'Тип', 'required': True, 'width': 40},
            {'name': 'description', 'label': 'Описание', 'width': 60, 'widget': 'text', 'height': 3},
        ],
        'list_query': """
            SELECT d.id, c.title AS conf_title, d.date, d.type, d.description, d.is_deleted
            FROM deadline d
            LEFT JOIN conference c ON d.conference_id = c.id
        """,
        'list_alias': 'd',
        'columns': [
            ('id', 'ID', 40, 'center'),
            ('conf_title', 'Конференция', 300, 'w'),
            ('date', 'Дата', 100, 'center'),
            ('type', 'Тип', 150, 'w'),
            ('description', 'Описание', 350, 'w'),
            ('is_deleted', 'Удалён', 70, 'center'),
        ],
        'search_cols': ['d.type', 'd.description'],
    },

    # ---------- ЗАЯВКИ ----------
    {
        'key': 'application',
        'title': 'Заявки',
        'table': 'application',
        'pk': 'id',
        'soft_delete': 'is_deleted',
        'fields': [
            {'name': 'participant_id', 'label': 'Участник', 'required': True, 'width': 50,
             'ref': {'table': 'participant', 'id_col': 'id', 'label_col': 'last_name',
                     'where': 'is_deleted = 0', 'order': 'last_name'}},
            {'name': 'conference_id', 'label': 'Конференция', 'required': True, 'width': 50,
             'ref': {'table': 'conference', 'id_col': 'id', 'label_col': 'title',
                     'where': 'is_deleted = 0', 'order': 'title'}},
            {'name': 'submission_date', 'label': 'Дата подачи (ГГГГ-ММ-ДД)', 'required': True, 'width': 20},
            {'name': 'role', 'label': 'Роль', 'required': True, 'width': 28,
             'options': ['докладчик', 'слушатель', 'соавтор']},
            {'name': 'status', 'label': 'Статус', 'required': True, 'width': 28,
             'options': ['новая', 'принята', 'отклонена']},
        ],
        'list_query': """
            SELECT a.id,
                   CONCAT(p.last_name, ' ', p.first_name) AS participant_name,
                   c.title AS conf_title,
                   a.submission_date, a.role, a.status, a.is_deleted
            FROM application a
            LEFT JOIN participant p ON a.participant_id = p.id
            LEFT JOIN conference c ON a.conference_id = c.id
        """,
        'list_alias': 'a',
        'columns': [
            ('id', 'ID', 40, 'center'),
            ('participant_name', 'Участник', 220, 'w'),
            ('conf_title', 'Конференция', 300, 'w'),
            ('submission_date', 'Дата подачи', 110, 'center'),
            ('role', 'Роль', 120, 'w'),
            ('status', 'Статус', 110, 'w'),
            ('is_deleted', 'Удалён', 70, 'center'),
        ],
        'search_cols': ['p.last_name', 'p.first_name', 'c.title', 'a.role', 'a.status'],
    },

    # ---------- ПОЛЬЗОВАТЕЛИ ----------
    {
        'key': 'user_account',
        'title': 'Пользователи',
        'table': 'user_account',
        'pk': 'id',
        'fields': [
            {'name': 'login', 'label': 'Логин', 'required': True, 'width': 30},
            {'name': 'password_hash', 'label': 'Хэш пароля', 'required': True, 'width': 40},
            {'name': 'email', 'label': 'Email', 'required': True, 'width': 30},
            {'name': 'role_id', 'label': 'Роль', 'required': True, 'width': 30,
             'ref': {'table': 'role', 'id_col': 'id', 'label_col': 'name', 'order': 'name'}},
            {'name': 'is_active', 'label': 'Активен', 'width': 10, 'options': ['0', '1']},
        ],
        'list_query': """
            SELECT ua.id, ua.login, ua.email, r.name AS role_name, ua.is_active
            FROM user_account ua
            LEFT JOIN role r ON ua.role_id = r.id
        """,
        'list_alias': 'ua',
        'columns': [
            ('id', 'ID', 50, 'center'),
            ('login', 'Логин', 200, 'w'),
            ('email', 'Email', 250, 'w'),
            ('role_name', 'Роль', 150, 'w'),
            ('is_active', 'Активен', 100, 'center'),
        ],
        'search_cols': ['ua.login', 'ua.email'],
    },

    # ---------- РОЛИ ----------
    {
        'key': 'role',
        'title': 'Роли',
        'table': 'role',
        'pk': 'id',
        'fields': [
            {'name': 'name', 'label': 'Название', 'required': True, 'width': 30},
            {'name': 'description', 'label': 'Описание', 'width': 60, 'widget': 'text', 'height': 3},
        ],
        'list_query': "SELECT id, name, description FROM role",
        'list_alias': 'role',
        'columns': [
            ('id', 'ID', 50, 'center'),
            ('name', 'Название', 200, 'w'),
            ('description', 'Описание', 500, 'w'),
        ],
        'search_cols': ['name', 'description'],
    },

    # ---------- НАПОМИНАНИЯ ----------
    {
        'key': 'reminder',
        'title': 'Напоминания',
        'table': 'reminder',
        'pk': 'id',
        'fields': [
            {'name': 'user_account_id', 'label': 'Пользователь', 'required': True, 'width': 30,
             'ref': {'table': 'user_account', 'id_col': 'id', 'label_col': 'login', 'order': 'login'}},
            {'name': 'conference_id', 'label': 'Конференция', 'width': 40,
             'ref': {'table': 'conference', 'id_col': 'id', 'label_col': 'title',
                     'where': 'is_deleted = 0', 'order': 'title'}},
            {'name': 'deadline_id', 'label': 'Дедлайн (ID)', 'width': 15},
            {'name': 'remind_at', 'label': 'Когда (ГГГГ-ММ-ДД ЧЧ:ММ:СС)', 'required': True, 'width': 25},
            {'name': 'sent', 'label': 'Отправлено', 'width': 10, 'options': ['0', '1']},
        ],
        'list_query': """
            SELECT r.id, ua.login AS user_login, c.title AS conf_title,
                   r.deadline_id, r.remind_at, r.sent
            FROM reminder r
            LEFT JOIN user_account ua ON r.user_account_id = ua.id
            LEFT JOIN conference c ON r.conference_id = c.id
        """,
        'list_alias': 'r',
        'columns': [
            ('id', 'ID', 40, 'center'),
            ('user_login', 'Пользователь', 150, 'w'),
            ('conf_title', 'Конференция', 300, 'w'),
            ('deadline_id', 'Дедлайн', 80, 'center'),
            ('remind_at', 'Время', 160, 'center'),
            ('sent', 'Отправлено', 100, 'center'),
        ],
        'search_cols': ['ua.login', 'c.title'],
    },

    # ---------- НАСТРОЙКИ ----------
    {
        'key': 'setting',
        'title': 'Настройки',
        'table': 'setting',
        'pk': 'id',
        'fields': [
            {'name': 'key_name', 'label': 'Ключ', 'required': True, 'width': 40},
            {'name': 'value', 'label': 'Значение', 'width': 60},
            {'name': 'description', 'label': 'Описание', 'width': 60},
        ],
        'list_query': "SELECT id, key_name, value, description, updated_at FROM setting",
        'list_alias': 'setting',
        'columns': [
            ('id', 'ID', 40, 'center'),
            ('key_name', 'Ключ', 250, 'w'),
            ('value', 'Значение', 300, 'w'),
            ('description', 'Описание', 300, 'w'),
            ('updated_at', 'Обновлено', 160, 'center'),
        ],
        'search_cols': ['key_name', 'description'],
    },
]


# ==========================================================
# ВИД ОДНОЙ ТАБЛИЦЫ
# ==========================================================
class TableView(ttk.Frame):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.cfg = cfg
        self.field_widgets = {}
        self.field_ref_maps = {}
        self.field_configs = {f['name']: f for f in cfg['fields']}
        self.selected_pk = None
        self.selected_is_deleted = 0
        self.show_deleted_var = tk.IntVar(value=0)
        self.search_var = tk.StringVar()

        # Индекс колонки is_deleted (если есть)
        self.deleted_col_idx = None
        for i, (name, *_rest) in enumerate(cfg['columns']):
            if name == 'is_deleted':
                self.deleted_col_idx = i
                break

        self._build_title()
        self._build_form()
        self._build_buttons()
        self._build_search()
        self._build_tree()
        self._load_ref_options()
        self.refresh()

    def _build_title(self):
        t = ttk.Frame(self, padding=(10, 8, 10, 0))
        t.pack(fill="x")
        ttk.Label(t, text=self.cfg['title'], font=("TkDefaultFont", 12, "bold")).pack(anchor="w")

    def _build_form(self):
        form = ttk.LabelFrame(self, text="Данные", padding=10)
        form.pack(fill="x", padx=10, pady=(5, 0))

        row = 0
        col = 0
        for f in self.cfg['fields']:
            widget_type = f.get('widget', 'entry')
            required = f.get('required')
            label_text = f['label'] + (" *" if required else "")

            if widget_type == 'text':
                if col != 0:
                    row += 1
                    col = 0
                ttk.Label(form, text=label_text + ":").grid(
                    row=row, column=0, sticky="nw", padx=4, pady=4)
                w = tk.Text(form, width=f.get('width', 60),
                            height=f.get('height', 3), wrap="word")
                w.grid(row=row, column=1, columnspan=3, sticky="we",
                       padx=4, pady=4)
                row += 1
                col = 0
            else:
                ttk.Label(form, text=label_text + ":").grid(
                    row=row, column=col, sticky="w", padx=4, pady=4)

                if 'options' in f:
                    w = ttk.Combobox(form, values=f['options'],
                                     width=f.get('width', 28), state="readonly")
                elif 'ref' in f:
                    w = ttk.Combobox(form, width=f.get('width', 28), state="readonly")
                else:
                    w = ttk.Entry(form, width=f.get('width', 28))

                w.grid(row=row, column=col + 1, sticky="w", padx=4, pady=4)
                col += 2
                if col >= 4:
                    row += 1
                    col = 0

            self.field_widgets[f['name']] = w

    def _build_buttons(self):
        btns = ttk.Frame(self, padding=(10, 8))
        btns.pack(fill="x")

        ttk.Button(btns, text="Добавить", command=self.on_add).pack(side="left", padx=2)
        ttk.Button(btns, text="Изменить", command=self.on_update).pack(side="left", padx=2)

        del_text = "Удалить (мягко)" if self.cfg.get('soft_delete') else "Удалить"
        ttk.Button(btns, text=del_text, command=self.on_delete).pack(side="left", padx=2)

        if self.cfg.get('soft_delete'):
            ttk.Button(btns, text="Восстановить",
                       command=self.on_restore).pack(side="left", padx=2)

        if self.cfg.get('has_card'):
            ttk.Button(btns, text="Карточка…",
                       command=self.on_card).pack(side="left", padx=2)

        ttk.Button(btns, text="Очистить поля",
                   command=self.clear_form).pack(side="left", padx=2)

    def _build_search(self):
        sf = ttk.Frame(self, padding=(10, 0, 10, 8))
        sf.pack(fill="x")
        ttk.Label(sf, text="Поиск:").pack(side="left", padx=(0, 4))
        entry = ttk.Entry(sf, textvariable=self.search_var, width=40)
        entry.pack(side="left")
        entry.bind("<KeyRelease>", lambda e: self.refresh())

        ttk.Button(sf, text="Сбросить",
                   command=self._reset_search).pack(side="left", padx=6)

        if self.cfg.get('soft_delete'):
            ttk.Checkbutton(sf, text="Показывать удалённые",
                            variable=self.show_deleted_var,
                            command=self.refresh).pack(side="left", padx=20)

    def _build_tree(self):
        tf = ttk.Frame(self, padding=(10, 0, 10, 10))
        tf.pack(fill="both", expand=True)

        cols = [c[0] for c in self.cfg['columns']]
        self.tree = ttk.Treeview(tf, columns=cols, show="headings")

        for name, label, width, anchor in self.cfg['columns']:
            self.tree.heading(name, text=label)
            self.tree.column(name, width=width, anchor=anchor)

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.tag_configure("deleted_row", foreground="#909090")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        # Двойной клик — карточка
        if self.cfg.get('has_card'):
            self.tree.bind("<Double-1>", lambda e: self.on_card())

    def _load_ref_options(self):
        for f in self.cfg['fields']:
            if 'ref' in f:
                try:
                    options = fetch_ref_options(f['ref'])
                except mysql.connector.Error as err:
                    messagebox.showerror("Ошибка БД", str(err))
                    options = []
                self.field_ref_maps[f['name']] = {label: rid for rid, label in options}
                w = self.field_widgets[f['name']]
                if isinstance(w, ttk.Combobox):
                    w['values'] = [label for _, label in options]

    # ---------- ДАННЫЕ ----------
    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        search = self.search_var.get().strip()
        show_del = bool(self.show_deleted_var.get())

        q = self.cfg['list_query']
        conds = []
        params = []

        if self.cfg.get('soft_delete') and not show_del:
            conds.append(f"{self.cfg['list_alias']}.{self.cfg['soft_delete']} = 0")

        if search and self.cfg.get('search_cols'):
            ors = " OR ".join([f"{c} LIKE %s" for c in self.cfg['search_cols']])
            conds.append(f"({ors})")
            params.extend([f"%{search}%"] * len(self.cfg['search_cols']))

        if conds:
            q += " WHERE " + " AND ".join(conds)

        # Сортировка: сначала неудалённые, потом по pk
        if self.cfg.get('soft_delete'):
            q += f" ORDER BY {self.cfg['list_alias']}.{self.cfg['soft_delete']}, " \
                 f"{self.cfg['list_alias']}.{self.cfg['pk']}"
        else:
            q += f" ORDER BY {self.cfg['list_alias']}.{self.cfg['pk']}"

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(q, params)
            rows = cur.fetchall()
            cur.close()
            conn.close()
        except mysql.connector.Error as err:
            messagebox.showerror("Ошибка БД", str(err))
            return

        for row in rows:
            display = []
            for i, _ in enumerate(self.cfg['columns']):
                v = row[i]
                if v is None:
                    v = ""
                display.append(v)
            is_del = (
                self.deleted_col_idx is not None
                and row[self.deleted_col_idx] == 1
            )
            if is_del:
                self.tree.insert("", "end", values=display, tags=("deleted_row",))
            else:
                self.tree.insert("", "end", values=display)

    def _get_form_values(self):
        values = {}
        for f in self.cfg['fields']:
            w = self.field_widgets[f['name']]
            if isinstance(w, tk.Text):
                val = w.get("1.0", "end").strip()
            else:
                val = w.get().strip()

            if val == "":
                val = None

            if 'ref' in f and val is not None:
                rid = self.field_ref_maps[f['name']].get(val)
                if rid is None:
                    raise ValueError(f"Неверное значение в поле «{f['label']}»")
                val = rid

            if f.get('required') and val is None:
                raise ValueError(f"Поле «{f['label']}» обязательно")

            values[f['name']] = val
        return values

    def _fill_form(self, data):
        for f in self.cfg['fields']:
            name = f['name']
            val = data.get(name)
            w = self.field_widgets[name]
            if isinstance(w, tk.Text):
                w.delete("1.0", "end")
                if val is not None:
                    w.insert("1.0", str(val))
            elif isinstance(w, ttk.Combobox):
                if 'ref' in f:
                    rev = {v: k for k, v in self.field_ref_maps[name].items()}
                    w.set(rev.get(val, ""))
                else:
                    w.set("" if val is None else str(val))
            else:
                w.delete(0, "end")
                if val is not None:
                    w.insert(0, str(val))

    def clear_form(self):
        self.selected_pk = None
        self.selected_is_deleted = 0
        for f in self.cfg['fields']:
            w = self.field_widgets[f['name']]
            if isinstance(w, tk.Text):
                w.delete("1.0", "end")
            elif isinstance(w, ttk.Combobox):
                w.set("")
            else:
                w.delete(0, "end")
        self.tree.selection_remove(self.tree.selection())

    # ---------- КНОПКИ ----------
    def on_add(self):
        try:
            vals = self._get_form_values()
        except ValueError as e:
            messagebox.showwarning("Ошибка", str(e))
            return

        fields = list(vals.keys())
        placeholders = ", ".join(["%s"] * len(fields))
        q = f"INSERT INTO {self.cfg['table']} ({', '.join(fields)}) VALUES ({placeholders})"

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(q, [vals[f] for f in fields])
            conn.commit()
            cur.close()
            conn.close()
        except mysql.connector.Error as err:
            messagebox.showerror("Ошибка БД", str(err))
            return

        self.clear_form()
        self.refresh()

    def on_update(self):
        if self.selected_pk is None:
            messagebox.showwarning("Ошибка", "Выберите запись")
            return
        if self.selected_is_deleted:
            messagebox.showwarning("Ошибка",
                                   "Нельзя изменить удалённую запись — сначала восстановите")
            return

        try:
            vals = self._get_form_values()
        except ValueError as e:
            messagebox.showwarning("Ошибка", str(e))
            return

        fields = list(vals.keys())
        set_clause = ", ".join([f"{f}=%s" for f in fields])
        q = f"UPDATE {self.cfg['table']} SET {set_clause} WHERE {self.cfg['pk']}=%s"

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(q, [vals[f] for f in fields] + [self.selected_pk])
            conn.commit()
            cur.close()
            conn.close()
        except mysql.connector.Error as err:
            messagebox.showerror("Ошибка БД", str(err))
            return

        self.clear_form()
        self.refresh()

    def on_delete(self):
        if self.selected_pk is None:
            messagebox.showwarning("Ошибка", "Выберите запись")
            return

        if self.cfg.get('soft_delete'):
            if self.selected_is_deleted:
                messagebox.showinfo("Информация", "Запись уже удалена")
                return
            if not messagebox.askyesno("Подтверждение",
                                       "Пометить запись как удалённую?"):
                return
            q = f"UPDATE {self.cfg['table']} SET {self.cfg['soft_delete']}=1 " \
                f"WHERE {self.cfg['pk']}=%s"
        else:
            if not messagebox.askyesno("Подтверждение",
                                       "Удалить запись безвозвратно?"):
                return
            q = f"DELETE FROM {self.cfg['table']} WHERE {self.cfg['pk']}=%s"

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(q, (self.selected_pk,))
            conn.commit()
            cur.close()
            conn.close()
        except mysql.connector.Error as err:
            messagebox.showerror("Ошибка БД", str(err))
            return

        self.clear_form()
        self.refresh()

    def on_restore(self):
        if self.selected_pk is None:
            messagebox.showwarning("Ошибка", "Выберите запись")
            return
        if not self.selected_is_deleted:
            messagebox.showinfo("Информация", "Запись не удалена")
            return

        q = f"UPDATE {self.cfg['table']} SET {self.cfg['soft_delete']}=0 " \
            f"WHERE {self.cfg['pk']}=%s"
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(q, (self.selected_pk,))
            conn.commit()
            cur.close()
            conn.close()
        except mysql.connector.Error as err:
            messagebox.showerror("Ошибка БД", str(err))
            return

        self.clear_form()
        self.refresh()

    def on_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0], "values")
        pk_idx = [c[0] for c in self.cfg['columns']].index('id')
        self.selected_pk = int(values[pk_idx])

        if self.deleted_col_idx is not None:
            self.selected_is_deleted = 1 if values[self.deleted_col_idx] == 1 else 0

        # Загружаем полную строку из БД
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT * FROM {self.cfg['table']} WHERE {self.cfg['pk']}=%s",
                    (self.selected_pk,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row:
            self._fill_form(row)

    def on_card(self):
        if self.selected_pk is None:
            messagebox.showwarning("Ошибка", "Выберите участника")
            return
        CardWindow(self, self.selected_pk)

    def _reset_search(self):
        self.search_var.set("")
        self.refresh()


# ==========================================================
# КАРТОЧКА УЧАСТНИКА
# ==========================================================
class CardWindow(tk.Toplevel):
    def __init__(self, parent, participant_id):
        super().__init__(parent)
        self.title(f"Карточка участника #{participant_id}")
        self.geometry("850x600")
        self.configure(bg="#e0e0e0")
        self.transient(parent)
        self._build(participant_id)

    def _build(self, pid):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT p.*, u.name AS univ_name, u.city AS univ_city, u.website AS univ_site
            FROM participant p
            LEFT JOIN university u ON p.university_id = u.id
            WHERE p.id = %s
        """, (pid,))
        p = cur.fetchone()

        if not p:
            cur.close()
            conn.close()
            ttk.Label(self, text="Участник не найден").pack(pady=20)
            return

        # --- Шапка ---
        header = tk.Frame(self, bg="#c8c8c8", pady=12)
        header.pack(fill="x")
        full_name = f"{p['last_name']} {p['first_name']}"
        if p['middle_name']:
            full_name += f" {p['middle_name']}"
        tk.Label(header, text=full_name, font=("TkDefaultFont", 15, "bold"),
                 bg="#c8c8c8", fg="#000").pack()

        # --- Информация ---
        info = tk.Frame(self, bg="#e0e0e0", padx=20, pady=10)
        info.pack(fill="x")

        rows = [
            ("ID:", p['id']),
            ("Email:", p['email']),
            ("Статус:", p['status']),
            ("Вуз:", p.get('univ_name') or "—"),
            ("Город:", p.get('univ_city') or "—"),
            ("Сайт вуза:", p.get('univ_site') or "—"),
        ]
        for i, (k, v) in enumerate(rows):
            tk.Label(info, text=k, bg="#e0e0e0", fg="#000", anchor="w",
                     font=("TkDefaultFont", 10, "bold")).grid(
                row=i, column=0, sticky="w", padx=(0, 10), pady=2)
            tk.Label(info, text=str(v), bg="#e0e0e0", fg="#000",
                     anchor="w").grid(row=i, column=1, sticky="w", pady=2)

        # --- Вкладки ---
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        apps = self._fetch_all(cur, """
            SELECT a.id, c.title, a.submission_date, a.role, a.status
            FROM application a
            JOIN conference c ON a.conference_id = c.id
            WHERE a.participant_id = %s AND a.is_deleted = 0
            ORDER BY a.submission_date DESC
        """, (pid,))
        self._add_tab(nb, f"Заявки ({len(apps)})",
                      ["ID", "Конференция", "Дата подачи", "Роль", "Статус"], apps)

        pres = self._fetch_all(cur, """
            SELECT p.id, p.title, p.type, p.status, c.title AS conf
            FROM presentation p
            JOIN conference c ON p.conference_id = c.id
            WHERE p.author_id = %s AND p.is_deleted = 0
        """, (pid,))
        self._add_tab(nb, f"Доклады автора ({len(pres)})",
                      ["ID", "Тема", "Тип", "Статус", "Конференция"], pres)

        coauth = self._fetch_all(cur, """
            SELECT p.id, p.title, p.type, p.status, c.title AS conf
            FROM coauthor co
            JOIN presentation p ON co.presentation_id = p.id
            JOIN conference c ON p.conference_id = c.id
            WHERE co.participant_id = %s AND p.is_deleted = 0
        """, (pid,))
        self._add_tab(nb, f"Соавторство ({len(coauth)})",
                      ["ID", "Тема", "Тип", "Статус", "Конференция"], coauth)

        cur.close()
        conn.close()

    def _fetch_all(self, cur, query, params):
        cur.execute(query, params)
        return cur.fetchall()

    def _add_tab(self, nb, title, headers, rows):
        frame = ttk.Frame(nb)
        nb.add(frame, text=title)

        tree = ttk.Treeview(frame, columns=[f"c{i}" for i in range(len(headers))],
                            show="headings")
        for i, h in enumerate(headers):
            tree.heading(f"c{i}", text=h)
            tree.column(f"c{i}", width=140, anchor="w")
        tree.column("c0", width=50, anchor="center")

        if not rows:
            ttk.Label(frame, text="Нет данных",
                      font=("TkDefaultFont", 10, "italic")).pack(pady=20)
            return

        # Определяем ключи из первой строки
        keys = list(rows[0].keys())
        for row in rows:
            tree.insert("", "end", values=[row.get(k, "") for k in keys])

        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")


# ==========================================================
# ГЛАВНОЕ ОКНО
# ==========================================================
class MainApp:
    def __init__(self, root):
        self.root = root
        self.root.title("База данных конференций")
        self.root.geometry("1250x780")
        self.root.configure(bg="#e0e0e0")

        style = ttk.Style()
        style.theme_use("default")
        style.configure("TLabel", background="#e0e0e0", foreground="#000000")
        style.configure("TFrame", background="#e0e0e0")
        style.configure("TLabelframe", background="#e0e0e0")
        style.configure("TLabelframe.Label", background="#e0e0e0", foreground="#000000")
        style.configure("TButton", padding=4)
        style.configure("Treeview", background="#ffffff",
                        fieldbackground="#ffffff", foreground="#000000")
        style.configure("TNotebook", background="#e0e0e0")

        self.current_view = None
        self.sidebar_buttons = {}

        self._build_sidebar()

        self.content = ttk.Frame(root)
        self.content.pack(side="left", fill="both", expand=True)

        self.show_table('participant')

    def _build_sidebar(self):
        sidebar = tk.Frame(self.root, bg="#c0c0c0", width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="ТАБЛИЦЫ", bg="#c0c0c0", fg="#000",
                 font=("TkDefaultFont", 11, "bold")).pack(pady=(14, 10))

        for cfg in TABLES:
            btn = tk.Button(
                sidebar, text=cfg['title'], anchor="w",
                bg="#dcdcdc", fg="#000", relief="flat",
                activebackground="#b0b0b0", activeforeground="#000",
                padx=12, pady=8, cursor="hand2",
                font=("TkDefaultFont", 10),
                command=lambda c=cfg: self.show_table(c['key'])
            )
            btn.pack(fill="x", padx=6, pady=1)
            self.sidebar_buttons[cfg['key']] = btn

    def show_table(self, key):
        # Подсветка активной кнопки
        for k, btn in self.sidebar_buttons.items():
            btn.configure(bg="#a8a8a8" if k == key else "#dcdcdc")

        if self.current_view:
            self.current_view.destroy()

        cfg = next(c for c in TABLES if c['key'] == key)
        self.current_view = TableView(self.content, cfg)
        self.current_view.pack(fill="both", expand=True)


if __name__ == "__main__":
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()
