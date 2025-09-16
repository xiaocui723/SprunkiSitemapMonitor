import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from .init import DB_PATH

def save_task_history(start_time: datetime, 
                     end_time: datetime, 
                     task_name: str,
                     status: str, 
                     error_message: str = None, 
                     details: str = None,
                     db_path: str = DB_PATH):
    """保存任务执行历史"""
    with sqlite3.connect(db_path) as conn:
        conn.execute('''
        INSERT INTO task_history 
        (start_time, end_time, task_name, status, error_message, details)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (start_time.isoformat(), 
              end_time.isoformat() if end_time else None,
              task_name, status, error_message, details))
        conn.commit()

def get_task_history(limit: int = 10, db_path: str = DB_PATH) -> List[Dict]:
    """获取任务执行历史"""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute('''
        SELECT * FROM task_history 
        ORDER BY start_time DESC LIMIT ?
        ''', (limit,))
        return [dict(row) for row in cursor.fetchall()]