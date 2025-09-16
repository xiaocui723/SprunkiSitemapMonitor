import sqlite3
from pathlib import Path
from typing import Dict

from .init import DB_PATH

def save_game_resource(path: str,
                       name: str = None,
                      cover: str = None,
                      src_url: str = None,
                      description: str = None,
                      db_path: str = DB_PATH):
    """保存游戏资源记录"""
    with sqlite3.connect(db_path) as conn:
        conn.execute('''
        INSERT INTO game_resources 
        (path, name, cover, src_url, description)
        VALUES (?, ?, ?, ?, ?)
        ''', (path, name, cover, src_url, description))
        conn.commit()

def get_game_resources(page: int = 1, 
                      per_page: int = 20, 
                      db_path: str = DB_PATH) -> Dict:
    """获取游戏资源列表，支持分页
    
    Args:
        page: 当前页码，从1开始
        per_page: 每页记录数
        db_path: 数据库路径
        
    Returns:
        Dict: {
            'items': List[Dict],  # 当前页的记录
            'total': int,         # 总记录数
            'pages': int,         # 总页数
            'has_next': bool,     # 是否有下一页
            'has_prev': bool      # 是否有上一页
        }
    """
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        
        # 获取总记录数
        total = conn.execute('SELECT COUNT(*) FROM game_resources').fetchone()[0]
        
        # 计算总页数
        pages = (total + per_page - 1) // per_page
        
        # 获取当前页数据
        offset = (page - 1) * per_page
        cursor = conn.execute('''
            SELECT * FROM game_resources 
            ORDER BY id DESC 
            LIMIT ? OFFSET ?
        ''', (per_page, offset))
        
        items = [dict(row) for row in cursor.fetchall()]
        
        return {
            'items': items,
            'total': total,
            'pages': pages,
            'has_next': page < pages,
            'has_prev': page > 1
        }

def get_game_by_path(path: str, db_path: str = DB_PATH) -> Dict:
    """根据路径获取特定游戏资源"""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute('''
        SELECT * FROM game_resources 
        WHERE path = ?
        ''', (path,))
        result = cursor.fetchone()
        return dict(result) if result else None
    