"""
Scrapy 爬虫启动器
支持：单爬虫 / 全量 / 指定数量 / 断点续爬
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings


def crawl(name: str = None, limit: int = 0, jobdir: str = None):
    """
    启动爬虫
    name:    爬虫名，None=全部活跃爬虫
    limit:   最多采集条数（0=不限制）
    jobdir:  断点续爬目录
    """
    from news_spider.spiders import SPIDER_MAP, ACTIVE_SPIDERS

    settings = get_project_settings()

    if limit > 0:
        settings.set("CLOSESPIDER_ITEMCOUNT", limit)

    process = CrawlerProcess(settings)

    if name:
        if name not in SPIDER_MAP:
            print(f"❌ 未知爬虫: {name}，可用: {list(SPIDER_MAP.keys())}")
            return
        if name not in ACTIVE_SPIDERS:
            print(f"⚠️ {name} 已停用，跳过")
            return
        process.crawl(SPIDER_MAP[name])
    else:
        for spider_name, spider_cls in SPIDER_MAP.items():
            if spider_name in ACTIVE_SPIDERS:
                print(f"  ✅ 启动: {spider_name}")
                process.crawl(spider_cls)
            else:
                print(f"  ⏭️  跳过: {spider_name} (已停用)")

    process.start()


def list_spiders():
    """列出所有爬虫状态"""
    from news_spider.spiders import SPIDER_MAP, ACTIVE_SPIDERS
    from crawler.config import SPIDERS

    print("=" * 55)
    print(f"{'爬虫':14s} {'状态':6s} {'目标':>8s} {'说明'}")
    print("=" * 55)
    for s in SPIDERS:
        name = s["name"]
        if name in SPIDER_MAP:
            if name in ACTIVE_SPIDERS:
                status = "✅ 启用"
            else:
                status = "⏸️ 停用"
        else:
            status = "❌ 未注册"
        print(f"  {name:12s} {status:6s} {s['max_pages']:>8,}  {s['label']}")
    print("=" * 55)
    print(f"  即将启动: {len(ACTIVE_SPIDERS)} 个爬虫 → 目标 {sum(s['max_pages'] for s in SPIDERS if s['name'] in ACTIVE_SPIDERS):,} 条")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Scrapy 爬虫启动器")
    parser.add_argument("--name", type=str, default="", help="爬虫名，默认全量")
    parser.add_argument("--limit", type=int, default=0, help="采集条数上限")
    parser.add_argument("--list", action="store_true", help="列出爬虫")
    parser.add_argument("--jobdir", type=str, default="", help="断点续爬目录")

    args = parser.parse_args()

    if args.list:
        list_spiders()
    elif args.name:
        crawl(name=args.name, limit=args.limit, jobdir=args.jobdir or None)
    else:
        crawl(limit=args.limit)
