"""
爬虫调度器
管理多个爬虫的执行、进度跟踪
"""

import time
import logging
import importlib
from datetime import datetime

from crawler.config import SPIDERS
from crawler.storage import count_pages, count_by_domain, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Scheduler] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("Scheduler")


def get_spider_class(name: str):
    """动态加载爬虫类"""
    module_map = {
        "xinhua": "crawler.spiders.xinhua.XinhuaSpider",
        "cctv": "crawler.spiders.cctv.CCTVSpider",
        "people": "crawler.spiders.people.PeopleSpider",
        "netease": "crawler.spiders.netease.NeteaseSpider",
        "csdn": "crawler.spiders.csdn.CSDNSpider",
        "thepaper": "crawler.spiders.thepaper.ThepaperSpider",
        "cnblogs": "crawler.spiders.cnblogs.CnblogsSpider",
        "gov": "crawler.spiders.gov.GovSpider",
        "douban": "crawler.spiders.douban.DoubanSpider",
        "gushiwen": "crawler.spiders.gushiwen.GushiwenSpider",
    }
    if name not in module_map:
        raise ValueError(f"未知爬虫: {name}，可用: {list(module_map.keys())}")

    module_path, class_name = module_map[name].rsplit(".", 1)
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def run_spider(spider_config: dict) -> int:
    """运行单个爬虫，返回爬取数量"""
    name = spider_config["name"]
    logger.info(f"=" * 50)
    logger.info(f"启动爬虫: {spider_config['label']} ({name})")
    logger.info(f"目标: {spider_config['max_pages']} 条")
    logger.info(f"=" * 50)

    spider_class = get_spider_class(name)
    spider = spider_class(spider_config)
    count = spider.crawl()

    logger.info(f"[{name}] 完成! 共采集 {count} 条")
    return count


def run_all(init=True):
    """运行所有已注册的爬虫"""
    if init:
        init_db()
        logger.info("数据库已初始化")

    total_crawled = 0
    total_target = sum(c["max_pages"] for c in SPIDERS)
    start_time = time.time()

    for config in SPIDERS:
        try:
            count = run_spider(config)
            total_crawled += count

            # 当前统计
            db_total = count_pages()
            domain_stats = count_by_domain()
            logger.info(f"\n当前累计: {db_total} 条")
            for ds in domain_stats:
                logger.info(f"  {ds['domain']}: {ds['count']} 条")

        except Exception as e:
            logger.error(f"爬虫 {config['name']} 运行失败: {e}")
            import traceback
            logger.error(traceback.format_exc())

        time.sleep(2)  # 两个爬虫之间间隔

    elapsed = time.time() - start_time
    logger.info(f"\n{'=' * 50}")
    logger.info(f"全量爬取完成!")
    logger.info(f"总目标: {total_target} 条")
    logger.info(f"本次采集: {total_crawled} 条")
    logger.info(f"耗时: {elapsed:.1f} 秒")
    logger.info(f"{'=' * 50}")


if __name__ == "__main__":
    run_all(init=True)
