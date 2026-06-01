import sqlite3
import os

DB_NAME = 'homework.db'

def init_db():
    # Если файл БД существует, но мы хотим обновить структуру, можно его удалить 
    # (раскомментируй следующую строку только один раз, если хочешь сбросить всё)
    # if os.path.exists(DB_NAME): os.remove(DB_NAME)
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS homework
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  subject TEXT,
                  task TEXT,
                  date TEXT,
                  is_completed INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

def add_homework(user_id, subject, task, date):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO homework (user_id, subject, task, date, is_completed) VALUES (?, ?, ?, ?, 0)",
              (user_id, subject, task, date))
    conn.commit()
    conn.close()

def get_schedule(user_id, date):
    """Возвращает список кортежей: (id, subject, task, date, is_completed)"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Явно запрашиваем колонки по порядку
    c.execute("SELECT id, subject, task, date, is_completed FROM homework WHERE user_id=? AND date=?", 
              (user_id, date))
    rows = c.fetchall()
    conn.close()
    return rows

def toggle_task_status(task_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Получаем текущий статус
    c.execute("SELECT is_completed FROM homework WHERE id=?", (task_id,))
    row = c.fetchone()
    
    if row:
        current_status = row[0]
        new_status = 0 if current_status == 1 else 1
        c.execute("UPDATE homework SET is_completed=? WHERE id=?", (new_status, task_id))
        conn.commit()
        conn.close()
        return new_status
    conn.close()
    return None