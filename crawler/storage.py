"""
数据库存储模块
封装 pages 表的 CRUD 操作
"""

import sqlite3
import json
from datetime import datetime
from init_db import get_connection, init_db
from contextlib import contextmanager


@contextmanager
def db_session():
    """数据库会话上下文管理器"""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_init():
    """确保数据库已初始化"""
    import os
    db_path = os.path.join(os.path.dirname(__file__), "..", "data", "crawler.db")
    if not os.path.exists(db_path):
        init_db()


def save_page(url, domain, title, content, summary="", publish_time="", category=""):
    """保存一篇文章，返回 page_id；重复 URL 返回 None"""
    ensure_init()
    with db_session() as conn:
        try:
            cursor = conn.execute(
                """INSERT INTO pages (url, domain, title, content, summary, publish_time, category)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (url, domain, title, content, summary, publish_time, category),
            )
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None  # URL 重复


def page_exists(url):
    """检查 URL 是否已存在"""
    ensure_init()
    with db_session() as conn:
        cursor = conn.execute("SELECT id FROM pages WHERE url = ?", (url,))
        return cursor.fetchone() is not None


def get_page(page_id):
    """获取单篇文章"""
    ensure_init()
    with db_session() as conn:
        cursor = conn.execute("SELECT * FROM pages WHERE id = ?", (page_id,))
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))
        return None


def get_all_pages(domain=None, limit=100, offset=0):
    """获取文章列表，可按域名筛选"""
    ensure_init()
    with db_session() as conn:
        if domain:
            cursor = conn.execute(
                "SELECT * FROM pages WHERE domain = ? ORDER BY crawl_time DESC LIMIT ? OFFSET ?",
                (domain, limit, offset),
            )
        else:
            cursor = conn.execute(
                "SELECT * FROM pages ORDER BY crawl_time DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def count_pages(domain=None):
    """统计文章数量"""
    ensure_init()
    with db_session() as conn:
        if domain:
            cursor = conn.execute("SELECT COUNT(*) FROM pages WHERE domain = ?", (domain,))
        else:
            cursor = conn.execute("SELECT COUNT(*) FROM pages")
        return cursor.fetchone()[0]


def count_by_domain():
    """按域名统计文章数量"""
    ensure_init()
    with db_session() as conn:
        cursor = conn.execute(
            "SELECT domain, COUNT(*) as cnt FROM pages GROUP BY domain ORDER BY cnt DESC"
        )
        return [{"domain": row[0], "count": row[1]} for row in cursor.fetchall()]


def save_tokens(page_id, tokenizer_name, tokens_list, elapsed=0):
    """保存分词结果"""
    ensure_init()
    with db_session() as conn:
        try:
            tokens_json = json.dumps(tokens_list, ensure_ascii=False)
            conn.execute(
                """INSERT INTO tokens (page_id, tokenizer, tokens, words_count, elapsed)
                   VALUES (?, ?, ?, ?, ?)""",
                (page_id, tokenizer_name, tokens_json, len(tokens_list), elapsed),
            )
            return True
        except sqlite3.IntegrityError:
            return False


def get_tokens(page_id, tokenizer_name):
    """获取分词结果"""
    ensure_init()
    with db_session() as conn:
        cursor = conn.execute(
            "SELECT tokens FROM tokens WHERE page_id = ? AND tokenizer = ?",
            (page_id, tokenizer_name),
        )
        row = cursor.fetchone()
        if row:
            return json.loads(row[0])
        return None


def save_analysis(page_id, sensitivity=None, sentiment=None, abuse=None):
    """保存或更新分析结果"""
    ensure_init()
    with db_session() as conn:
        # 检查是否已有记录
        cursor = conn.execute("SELECT id FROM analysis WHERE page_id = ?", (page_id,))
        existing = cursor.fetchone()

        sensitive_words_json = json.dumps(sensitivity.get("words", []), ensure_ascii=False) if sensitivity else None

        if existing:
            updates = []
            params = {}
            if sensitivity:
                updates.extend(["sensitivity_score = :s_score", "sensitivity_label = :s_label",
                                "sensitive_words = :s_words"])
                params.update({"s_score": sensitivity.get("score"), "s_label": sensitivity.get("label"),
                               "s_words": sensitive_words_json})
            if sentiment:
                updates.extend(["sentiment_label = :se_label", "sentiment_score = :se_score"])
                params.update({"se_label": sentiment.get("label"), "se_score": sentiment.get("score")})
            if abuse:
                updates.extend(["abuse_label = :a_label", "abuse_score = :a_score", "abuse_reason = :a_reason"])
                params.update({"a_label": abuse.get("label"), "a_score": abuse.get("score"),
                               "a_reason": abuse.get("reason")})
            if updates:
                params["pid"] = page_id
                sql = f"UPDATE analysis SET {', '.join(updates)} WHERE page_id = :pid"
                conn.execute(sql, params)
        else:
            conn.execute(
                """INSERT INTO analysis (page_id, sensitivity_score, sensitivity_label, sensitive_words,
                   sentiment_label, sentiment_score, abuse_label, abuse_score, abuse_reason)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    page_id,
                    sensitivity.get("score") if sensitivity else None,
                    sensitivity.get("label") if sensitivity else None,
                    sensitive_words_json,
                    sentiment.get("label") if sentiment else None,
                    sentiment.get("score") if sentiment else None,
                    abuse.get("label") if abuse else None,
                    abuse.get("score") if abuse else None,
                    abuse.get("reason") if abuse else None,
                ),
            )


def get_analysis(page_id):
    """获取分析结果"""
    ensure_init()
    with db_session() as conn:
        cursor = conn.execute("SELECT * FROM analysis WHERE page_id = ?", (page_id,))
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))
        return None


def get_stats():
    """获取全局统计信息"""
    ensure_init()
    with db_session() as conn:
        total = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
        tokenized = conn.execute(
            "SELECT COUNT(DISTINCT page_id) FROM tokens"
        ).fetchone()[0]
        analyzed = conn.execute(
            "SELECT COUNT(*) FROM analysis"
        ).fetchone()[0]
        domains = conn.execute(
            "SELECT domain, COUNT(*) as cnt FROM pages GROUP BY domain ORDER BY cnt DESC"
        ).fetchall()

        # 情感分布
        sentiment_dist = conn.execute(
            "SELECT sentiment_label, COUNT(*) FROM analysis WHERE sentiment_label IS NOT NULL GROUP BY sentiment_label"
        ).fetchall()

        # 敏感分布
        sensitivity_dist = conn.execute(
            "SELECT sensitivity_label, COUNT(*) FROM analysis WHERE sensitivity_label IS NOT NULL GROUP BY sensitivity_label"
        ).fetchall()

        return {
            "total_pages": total,
            "tokenized_pages": tokenized,
            "analyzed_pages": analyzed,
            "domain_distribution": [{"domain": d[0], "count": d[1]} for d in domains],
            "sentiment_distribution": {s[0]: s[1] for s in sentiment_dist},
            "sensitivity_distribution": {s[0]: s[1] for s in sensitivity_dist},
        }
