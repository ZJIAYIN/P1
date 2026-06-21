"""
Scrapy Pipeline — 数据持久化到 SQLite
复用 crawler/storage.py 的写入接口
"""

import logging
from itemadapter import ItemAdapter

logger = logging.getLogger("Pipeline")


class SqlitePipeline:
    """将文章写入 SQLite（复用已有的 storage 模块）"""

    def __init__(self):
        self._stats = {"total": 0, "new": 0, "duplicate": 0, "error": 0}

    def open_spider(self, spider):
        from crawler.storage import ensure_init
        ensure_init()
        logger.info(f"[Pipeline] 初始化完成，等待 {spider.name} 写入")

    def close_spider(self, spider):
        s = self._stats
        logger.info(
            f"[Pipeline] {spider.name} 写入完成: "
            f"新增 {s['new']} / 重复 {s['duplicate']} / 失败 {s['error']}"
        )

    def process_item(self, item, spider):
        from crawler.storage import save_page

        adapter = ItemAdapter(item)
        url = adapter.get("url", "")
        domain = adapter.get("domain", "")
        title = adapter.get("title", "")
        content = adapter.get("content", "")
        summary = adapter.get("summary", "")
        publish_time = adapter.get("publish_time", "")
        category = adapter.get("category", "")

        self._stats["total"] += 1

        if not content or len(content) < 20:
            self._stats["error"] += 1
            return item

        try:
            page_id = save_page(url, domain, title, content, summary, publish_time, category)
            if page_id:
                self._stats["new"] += 1
                if self._stats["new"] % 50 == 0:
                    logger.info(
                        f"[Pipeline] 已写入 {self._stats['new']} 条 "
                        f"(重复 {self._stats['duplicate']})"
                    )
            else:
                self._stats["duplicate"] += 1
        except Exception as e:
            self._stats["error"] += 1
            logger.warning(f"[Pipeline] 写入失败: {url[:50]} - {e}")

        return item
