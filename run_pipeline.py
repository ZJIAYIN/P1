"""
全流程处理脚本
1. 初始化数据库
2. 运行爬虫
3. 批量分词
4. 批量分析
"""

import sys
import os
import time
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Pipeline] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("Pipeline")


def step_init():
    """初始化数据库"""
    from init_db import init_db
    logger.info("=" * 40)
    logger.info("步骤 1: 初始化数据库")
    init_db()


def step_crawl():
    """运行爬虫"""
    from crawler.scheduler import run_all
    logger.info("=" * 40)
    logger.info("步骤 2: 运行爬虫")
    run_all(init=False)


def step_tokenize(limit=1000):
    """批量分词"""
    from crawler.storage import get_connection, save_tokens, count_pages
    from analysis.tokenizer import get_tokenizer, TOKENIZERS

    logger.info("=" * 40)
    logger.info(f"步骤 3: 批量分词 (限制 {limit} 篇)")

    conn = get_connection()
    rows = conn.execute(
        "SELECT id, content FROM pages WHERE status = 'raw' AND length(content) > 20 LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()

    if not rows:
        logger.info("没有需要分词的文章")
        return

    logger.info(f"待分词文章: {len(rows)} 篇")

    for name in TOKENIZERS:
        logger.info(f"使用分词器: {name}")
        tokenizer = get_tokenizer(name)
        success = 0
        fail = 0
        start = time.time()

        for page_id, content in rows:
            try:
                tokens, elapsed = tokenizer.tokenize_with_time(content[:5000])
                save_tokens(page_id, name, tokens, elapsed)
                success += 1
            except Exception as e:
                fail += 1
                if fail <= 3:
                    logger.warning(f"  分词失败 page_id={page_id}: {e}")

            if (success + fail) % 100 == 0:
                logger.info(f"  进度: {success + fail}/{len(rows)}")

        elapsed = time.time() - start
        logger.info(f"  {name} 完成: 成功 {success}, 失败 {fail}, 耗时 {elapsed:.1f}s")

    # 更新状态
    conn = get_connection()
    page_ids = [r[0] for r in rows]
    placeholders = ",".join("?" for _ in page_ids)
    conn.execute(
        f"UPDATE pages SET status = 'tokenized' WHERE id IN ({placeholders})",
        page_ids,
    )
    conn.commit()
    conn.close()
    logger.info(f"分词完成，已更新 {len(page_ids)} 篇文章状态")


def step_analyze(limit=500):
    """批量文本分析"""
    from crawler.storage import get_connection, save_analysis
    from analysis.sensitive import get_detector as get_sensitive
    from analysis.sentiment import get_analyzer as get_sentiment
    from analysis.abuse_detector import get_detector as get_abuse

    logger.info("=" * 40)
    logger.info(f"步骤 4: 批量分析 (限制 {limit} 篇)")

    conn = get_connection()
    rows = conn.execute(
        """SELECT p.id, p.content FROM pages p
           LEFT JOIN analysis a ON p.id = a.page_id
           WHERE a.id IS NULL AND length(p.content) > 20
           LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()

    if not rows:
        logger.info("没有需要分析的文章")
        return

    logger.info(f"待分析文章: {len(rows)} 篇")

    sensitive = get_sensitive()
    sentiment = get_sentiment()
    abuse = get_abuse()

    success = 0
    start = time.time()

    for page_id, content in rows:
        try:
            s_result = sensitive.detect(content)
            se_result = sentiment.analyze(content)
            a_result = abuse.detect(content)

            save_analysis(
                page_id,
                sensitivity={
                    "score": s_result["score"],
                    "label": s_result["label"],
                    "words": [w[0] for w in s_result["matches"]],
                },
                sentiment={
                    "score": se_result["score"],
                    "label": se_result["label"],
                },
                abuse={
                    "label": a_result["label"],
                    "score": a_result["score"],
                    "reason": a_result["reason"],
                },
            )
            success += 1
        except Exception as e:
            logger.warning(f"分析失败 page_id={page_id}: {e}")

        if success % 100 == 0:
            logger.info(f"  进度: {success}/{len(rows)}")

    elapsed = time.time() - start
    logger.info(f"分析完成: 成功 {success}/{len(rows)}, 耗时 {elapsed:.1f}s")


def show_stats():
    """展示统计信息"""
    from crawler.storage import get_stats, count_pages

    logger.info("=" * 40)
    logger.info("当前数据统计")
    try:
        stats = get_stats()
        logger.info(f"总文章数: {stats['total_pages']}")
        logger.info(f"已分词: {stats['tokenized_pages']}")
        logger.info(f"已分析: {stats['analyzed_pages']}")
        for d in stats.get("domain_distribution", []):
            logger.info(f"  {d['domain']}: {d['count']}")
    except Exception as e:
        logger.warning(f"获取统计失败: {e}")


def run_all_steps(crawl=False, tokenize=True, analyze=True, limit_tokenize=1000, limit_analyze=500):
    """全流程执行"""
    step_init()

    if crawl:
        step_crawl()

    if tokenize:
        step_tokenize(limit=limit_tokenize)

    if analyze:
        step_analyze(limit=limit_analyze)

    show_stats()
    logger.info("=" * 40)
    logger.info("全流程完成！")
    logger.info("启动 Streamlit: streamlit run app/main.py")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="全流程处理脚本")
    parser.add_argument("--crawl", action="store_true", help="运行爬虫")
    parser.add_argument("--no-tokenize", action="store_true", help="跳过分词")
    parser.add_argument("--no-analyze", action="store_true", help="跳过分析")
    parser.add_argument("--tokenize-limit", type=int, default=1000)
    parser.add_argument("--analyze-limit", type=int, default=500)

    args = parser.parse_args()

    run_all_steps(
        crawl=args.crawl,
        tokenize=not args.no_tokenize,
        analyze=not args.no_analyze,
        limit_tokenize=args.tokenize_limit,
        limit_analyze=args.analyze_limit,
    )
