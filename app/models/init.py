import os
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / 'data' / 'data.db'

def init_db(db_name: str = "data.db"):
    """
    初始化数据库，读取并执行所有 SQL 文件
    
    Args:
        db_name: 数据库文件名，默认为 'data.db'
    """
    # 获取项目根目录
    root_dir = Path(__file__).parent.parent.parent
    
    # 确保 data 目录存在
    data_dir = root_dir / 'data'
    data_dir.mkdir(exist_ok=True)
    
    # 构建数据库文件完整路径
    db_path = data_dir / db_name
    
    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 获取 sql 文件夹路径
        sql_dir = root_dir / 'sql'
        
        # 读取所有 .sql 文件
        sql_files = sorted(sql_dir.glob('*.sql'))
        
        # 执行每个 SQL 文件
        for sql_file in sql_files:
            print(f"正在执行 SQL 文件: {sql_file.name}")
            with open(sql_file, 'r', encoding='utf-8') as f:
                sql_content = f.read()
                
            # 分割多条 SQL 语句并逐个执行
            statements = sql_content.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement:  # 跳过空语句
                    cursor.execute(statement)
        
        # 提交事务
        conn.commit()
        print("数据库初始化完成")
        
    except Exception as e:
        # 发生错误时回滚
        conn.rollback()
        print(f"数据库初始化失败: {str(e)}")
        raise
    
    finally:
        # 关闭连接
        cursor.close()
        conn.close()
