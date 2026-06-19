"""
爬虫测试脚本
逐个测试每个爬虫，每站先爬 50 条验证
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from crawler.config import SPIDERS
from crawler.storage import count_pages, init_db


def test_spider(spider_config: dict, limit: int = 50):
    """测试单个爬虫"""
    from crawler.scheduler import get_spider_class

    name = spider_config["name"]
    label = spider_config["label"]
    print(f"\n{'='*50}")
    print(f"🧪 测试: {label} ({name})")
    print(f"  目标: {limit} 条")
    print(f"{'='*50}")

    try:
        spider_class = get_spider_class(name)
        spider = spider_class(spider_config)
        count = spider.crawl(limit)
        print(f"  ✅ {label}: 成功爬取 {count} 条")
        return count
    except Exception as e:
        print(f"  ❌ {label}: 失败 - {e}")
        import traceback
        traceback.print_exc()
        return 0


def test_one(name: str, limit: int = 50):
    """测试指定爬虫"""
    for config in SPIDERS:
        if config["name"] == name:
            test_spider(config, limit)
            break
    else:
        print(f"❌ 未知爬虫: {name}，可选: {[c['name'] for c in SPIDERS]}")


def test_all(limit: int = 50):
    """测试所有爬虫"""
    init_db()
    total = 0

    for config in SPIDERS:
        count = test_spider(config, limit)
        total += count

    print(f"\n{'='*50}")
    print(f"📊 测试完成!")
    db_total = count_pages()
    print(f"   本次采集: {total} 条")
    print(f"   数据库总计: {db_total} 条")
    print(f"{'='*50}")


def test_batch(names: list[str], limit: int = 50):
    """测试指定几个爬虫"""
    init_db()
    total = 0

    for config in SPIDERS:
        if config["name"] in names:
            count = test_spider(config, limit)
            total += count

    print(f"\n📊 共采集: {total} 条")
    print(f"数据库总计: {count_pages()} 条")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="爬虫测试脚本")
    parser.add_argument("--all", action="store_true", help="测试所有爬虫")
    parser.add_argument("--name", type=str, default="", help="测试指定爬虫，如 xinhua")
    parser.add_argument("--limit", type=int, default=50, help="每个爬虫测试条数")

    args = parser.parse_args()

    if args.name:
        test_one(args.name, args.limit)
    elif args.all:
        test_all(args.limit)
    else:
        # 默认测试所有
        test_all(args.limit)
