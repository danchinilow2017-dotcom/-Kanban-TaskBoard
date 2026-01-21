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
