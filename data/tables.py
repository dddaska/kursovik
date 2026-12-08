TABLES = [
    {
        'key': 'participant',
        'title': 'Участники',
        'table': 'participant',
        'pk': 'id',
        'soft_delete': 'is_deleted',
        'fields': [
            {'name': 'last_name', 'label': 'Фамилия', 'required': True, 'width': 28},
            {'name': 'first_name', 'label': 'Имя', 'required': True, 'width': 28},
            {'name': 'middle_name', 'label': 'Отчество', 'width': 28},
            {'name': 'email', 'label': 'Email', 'required': True, 'width': 28},
            {'name': 'university_id', 'label': 'Вуз', 'required': True, 'width': 40,
             'ref': {'table': 'university', 'id_col': 'id', 'label_col': 'name', 'order': 'name'}},
            {'name': 'status', 'label': 'Статус', 'required': True, 'width': 28,
             'options': ['студент', 'преподаватель', 'сотрудник']},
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
]
