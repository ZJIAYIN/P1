"""
数据库初始化脚本
创建 SQLite 数据库及三张核心表：pages, tokens, analysis
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "crawler.db")


def get_connection(db_path=None):
    """获取数据库连接"""
    path = db_path or DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path=None):
    """初始化数据库，创建所有表"""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # 原始网页数据表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            domain TEXT NOT NULL,
            title TEXT,
            content TEXT NOT NULL,
            summary TEXT,
            publish_time TEXT,
            crawl_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            category TEXT,
            status TEXT DEFAULT 'raw'
        )
    """)

    # 分词结果表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            page_id INTEGER NOT NULL,
            tokenizer TEXT NOT NULL,
            tokens TEXT NOT NULL,
            words_count INTEGER,
            elapsed REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (page_id) REFERENCES pages(id) ON DELETE CASCADE,
            UNIQUE(page_id, tokenizer)
        )
    """)

    # 分析结果表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            page_id INTEGER NOT NULL,
            sensitivity_score REAL,
            sensitivity_label TEXT,
            sensitive_words TEXT,
            sentiment_label TEXT,
            sentiment_score REAL,
            abuse_label TEXT,
            abuse_score REAL,
            abuse_reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (page_id) REFERENCES pages(id) ON DELETE CASCADE,
            UNIQUE(page_id)
        )
    """)

    # 索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_pages_domain ON pages(domain)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_pages_status ON pages(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_pages_publish_time ON pages(publish_time)")

    conn.commit()
    conn.close()
    print(f"[✓] 数据库初始化完成: {db_path or DB_PATH}")


if __name__ == "__main__":
    init_db()
