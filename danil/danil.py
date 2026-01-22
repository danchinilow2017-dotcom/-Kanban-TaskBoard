"""
Простая Kanban-доска для управления задачами / заказами.

Технологии:
- Python 3
- GUI: Tkinter (tk, ttk, messagebox)
- База данных: SQLite (файл taskboard.db)

Функции:
- создание задач
- просмотр задач по статусам (колонки)
- редактирование задач
- удаление задач
"""

import sqlite3
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox


# ------------------------ Конфигурация приложения ------------------------- #

STATUSES = [
    "Новая заявка",
    "В раскрое",
    "На сборке",
    "Готово к отгрузке",
]

PRIORITIES = [
    "Низкий",
    "Средний",
    "Высокий",
    "Критичный",
]

DB_FILE = "taskboard.db"


# ---------------------------- Работа с базой ------------------------------ #

class TaskDatabase:
    """Обёртка над SQLite для таблицы задач."""

    def __init__(self, db_file):
        self.conn = sqlite3.connect(db_file)
        self.conn.row_factory = sqlite3.Row
        self._create_table()

    def _create_table(self):
        sql = """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL,
            priority TEXT NOT NULL,
            due_date TEXT,
            assignee TEXT,
            created_at TEXT NOT NULL
        );
        """
        self.conn.execute(sql)
        self.conn.commit()

    def create_task(self, title, description, status, priority, due_date, assignee):
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO tasks
                (title, description, status, priority, due_date, assignee, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (title, description, status, priority, due_date, assignee, created_at),
        )
        self.conn.commit()
        return cur.lastrowid

    def update_task(self, task_id, title, description, status, priority, due_date, assignee):
        self.conn.execute(
            """
            UPDATE tasks
               SET title = ?,
                   description = ?,
                   status = ?,
                   priority = ?,
                   due_date = ?,
                   assignee = ?
             WHERE id = ?
            """,
            (title, description, status, priority, due_date, assignee, task_id),
        )
        self.conn.commit()

    def delete_task(self, task_id):
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def get_task(self, task_id):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return cur.fetchone()

    def get_tasks_by_status(self, status):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM tasks WHERE status = ? ORDER BY id DESC",
            (status,),
        )
        return cur.fetchall()

    def close(self):
        self.conn.close()


# ------------------------------ GUI-приложение ----------------------------- #

class TaskBoardApp(tk.Tk):
    """Главное окно приложения с канбан-доской."""

    def __init__(self, db):
        # НИЧЕГО не передаём в Tk
        tk.Tk.__init__(self)

        self.db = db

        # Для каждого listbox храним соответствие индекс -> id задачи
        self.listbox_task_ids = {}

        self.title("Kanban-доска задач")
        self.geometry("1200x650")
        self.configure(bg="#f6f3ff")

        self._create_widgets()
        self._load_all_columns()

    # ------------------------ Построение интерфейса ------------------------ #

    def _create_widgets(self):
        # Верхняя панель
        header_frame = tk.Frame(self, bg="#f6f3ff", padx=10, pady=10)
        header_frame.pack(side=tk.TOP, fill=tk.X)

        title_label = tk.Label(
            header_frame,
            text="Управление задачами / заказами",
            font=("Segoe UI", 16, "bold"),
            bg="#f6f3ff",
        )
        title_label.pack(side=tk.LEFT)

        new_task_btn = ttk.Button(
            header_frame,
            text="Новая задача",
            command=self._on_new_task_clicked,
        )
        new_task_btn.pack(side=tk.RIGHT, padx=5)

        # Основная область: слева доска, справа форма
        main_frame = tk.Frame(self, bg="#f6f3ff")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        board_frame = tk.Frame(main_frame, bg="#f6f3ff")
        board_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        form_frame = tk.Frame(main_frame, bg="#ffffff", bd=1, relief=tk.SOLID)
        form_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        self.column_listboxes = {}
        self.column_counters = {}

        # Колонки-статусы
        for status in STATUSES:
            col_frame = tk.Frame(board_frame, bg="#f6f3ff", padx=5, pady=5)
            col_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            # Заголовок колонки
            header = tk.Frame(col_frame, bg="#e5ddff")
            header.pack(side=tk.TOP, fill=tk.X)

            lbl = tk.Label(
                header,
                text=status,
                font=("Segoe UI", 11, "bold"),
                bg="#e5ddff",
            )
            lbl.pack(side=tk.LEFT, padx=5, pady=3)

            counter_label = tk.Label(
                header,
                text="0",
                font=("Segoe UI", 10),
                bg="#e5ddff",
                fg="#555555",
            )
            counter_label.pack(side=tk.RIGHT, padx=5)
            self.column_counters[status] = counter_label

            # Список задач
            listbox = tk.Listbox(
                col_frame,
                font=("Segoe UI", 10),
                activestyle="none",
                selectmode=tk.SINGLE,
            )
            listbox.pack(fill=tk.BOTH, expand=True)

            listbox.bind("<<ListboxSelect>>", self._on_task_selected)

            self.column_listboxes[status] = listbox
            self.listbox_task_ids[listbox] = {}

        # Правая панель – карточка задачи
        form_title = tk.Label(
            form_frame,
            text="Карточка задачи",
            font=("Segoe UI", 12, "bold"),
            bg="#ffffff",
        )
        form_title.pack(padx=10, pady=(10, 5), anchor="w")

        fields_frame = tk.Frame(form_frame, bg="#ffffff")
        fields_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # ID
        tk.Label(fields_frame, text="ID:", bg="#ffffff").grid(
            row=0, column=0, sticky="w"
        )
        self.entry_id = tk.Entry(fields_frame, state="readonly", width=10)
        self.entry_id.grid(row=0, column=1, sticky="w", pady=2)

        # Название
        tk.Label(fields_frame, text="Название:", bg="#ffffff").grid(
            row=1, column=0, sticky="w"
        )
        self.entry_title = tk.Entry(fields_frame, width=40)
        self.entry_title.grid(row=1, column=1, columnspan=2, sticky="we", pady=2)

        # Описание
        tk.Label(fields_frame, text="Описание:", bg="#ffffff").grid(
            row=2, column=0, sticky="nw"
        )
        self.text_description = tk.Text(fields_frame, width=40, height=6)
        self.text_description.grid(
            row=2, column=1, columnspan=2, sticky="we", pady=2
        )

        # Статус
        tk.Label(fields_frame, text="Статус:", bg="#ffffff").grid(
            row=3, column=0, sticky="w"
        )
        self.combo_status = ttk.Combobox(
            fields_frame,
            values=STATUSES,
            state="readonly",
        )
        self.combo_status.grid(row=3, column=1, sticky="we", pady=2)

        # Приоритет
        tk.Label(fields_frame, text="Приоритет:", bg="#ffffff").grid(
            row=4, column=0, sticky="w"
        )
        self.combo_priority = ttk.Combobox(
            fields_frame,
            values=PRIORITIES,
            state="readonly",
        )
        self.combo_priority.grid(row=4, column=1, sticky="we", pady=2)
        self.combo_priority.set("Средний")

        # Срок
        tk.Label(fields_frame, text="Срок (YYYY-MM-DD):", bg="#ffffff").grid(
            row=5, column=0, sticky="w"
        )
        self.entry_due_date = tk.Entry(fields_frame, width=20)
        self.entry_due_date.grid(row=5, column=1, sticky="w", pady=2)

        # Ответственный
        tk.Label(fields_frame, text="Ответственный:", bg="#ffffff").grid(
            row=6, column=0, sticky="w"
        )
        self.entry_assignee = tk.Entry(fields_frame, width=30)
        self.entry_assignee.grid(row=6, column=1, sticky="we", pady=2)

        fields_frame.columnconfigure(1, weight=1)

        # Кнопки
        buttons_frame = tk.Frame(form_frame, bg="#ffffff")
        buttons_frame.pack(fill=tk.X, padx=10, pady=10)

        btn_create = ttk.Button(
            buttons_frame,
            text="Создать",
            command=self._on_create_clicked,
        )
        btn_create.pack(side=tk.LEFT, padx=5)

        btn_save = ttk.Button(
            buttons_frame,
            text="Сохранить изменения",
            command=self._on_save_clicked,
        )
        btn_save.pack(side=tk.LEFT, padx=5)

        btn_delete = ttk.Button(
            buttons_frame,
            text="Удалить",
            command=self._on_delete_clicked,
        )
        btn_delete.pack(side=tk.LEFT, padx=5)