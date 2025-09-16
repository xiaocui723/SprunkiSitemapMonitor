import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List
from urllib.parse import urlparse
from .init import DB_PATH

def save_to_database(urls: List[str], db_path: str = DB_PATH):
    """将URL保存到数据库"""
    current_time = datetime.now().isoformat()
    index = 0
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        for url in urls:
            try:
                parsed_url = urlparse(url)
                domain = parsed_url.netloc
                path = parsed_url.path.rstrip('/') or '/'
                
                # 检查 domain 和 path 组合是否已经存在
                cursor.execute("""
                    SELECT COUNT(*) FROM sitemap_urls 
                    WHERE domain = ? AND path = ?
                """, (domain, path))
     
                if cursor.fetchone()[0] > 0:
                    continue
                
                cursor.execute("""
                    INSERT OR IGNORE INTO sitemap_urls 
                    (url, domain, path, last_updated, first_discovered) 
                    VALUES (?, ?, ?, ?, ?)
                """, (url, domain, path, current_time, current_time))
                index += 1

            except sqlite3.IntegrityError as e:
                print(f"数据库完整性错误 {url}: {e}")
                continue
            except Exception as e:
                print(f"插入URL时发生错误 {url}: {e}")
                continue
        
        conn.commit() 
    return index

def get_uncollected_url():
    """获取最早的一条未采集的URL数据
    
    Returns:
        tuple: (id, url, domain, path) 或 None(如果没有未采集的数据)
    """
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, url, domain, path 
            FROM sitemap_urls 
            WHERE is_collected = 0
            ORDER BY first_discovered ASC
            LIMIT 1
        """)
        return cursor.fetchone()

def mark_collected(path: str):
    """将指定path的URL标记为已采集
    
    Args:
        path: URL的路径
    """
    current_time = datetime.now().isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE sitemap_urls 
            SET is_collected = 1,
                last_collected = ?
            WHERE path = ?
        """, (current_time, path))
        conn.commit()