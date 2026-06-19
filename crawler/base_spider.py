"""
爬虫基类
定义爬虫的统一接口和通用工具方法
"""

import time
import logging
import requests
from abc import ABC, abstractmethod
from crawler.storage import save_page, page_exists
from crawler.config import REQUEST_CONFIG

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("Spider")


class BaseSpider(ABC):
    """爬虫基类，所有网站爬虫继承此类"""

    def __init__(self, config: dict):
        self.name = config["name"]
        self.domain = config["domain"]
        self.label = config["label"]
        self.start_urls = config["start_urls"]
        self.category = config.get("category", "")
        self.max_pages = config.get("max_pages", 10000)
        self.session = requests.Session()
        self.session.headers.update(REQUEST_CONFIG["headers"])
        self.delay = REQUEST_CONFIG["delay"]
        self.timeout = REQUEST_CONFIG["timeout"]
        self.max_retries = REQUEST_CONFIG["max_retries"]

    @abstractmethod
    def parse_list(self, html: str, base_url: str) -> list[str]:
        """从列表页 HTML 中提取文章 URL 列表"""
        ...

    @abstractmethod
    def parse_detail(self, html: str, url: str) -> dict:
        """从详情页 HTML 中提取文章信息
        返回: {title, content, summary, publish_time}
        """
        ...

    def fetch(self, url: str) -> str | None:
        """请求 URL 返回 HTML，失败返回 None"""
        for attempt in range(self.max_retries):
            try:
                resp = self.session.get(url, timeout=self.timeout)
                resp.encoding = resp.apparent_encoding
                if resp.status_code == 200:
                    return resp.text
                else:
                    logger.warning(f"[{self.name}] HTTP {resp.status_code}: {url}")
            except Exception as e:
                logger.warning(f"[{self.name}] 请求失败 (尝试 {attempt+1}/{self.max_retries}): {url} - {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(1)
        return None

    def extract_links_from_list(self, list_url: str) -> list[str]:
        """获取一个列表页上的所有文章链接"""
        html = self.fetch(list_url)
        if not html:
            return []
        return self.parse_list(html, list_url)

    def crawl_detail(self, url: str) -> dict | None:
        """爬取单篇文章详情"""
        html = self.fetch(url)
        if not html:
            return None
        try:
            data = self.parse_detail(html, url)
            data.setdefault("title", "")
            data.setdefault("content", "")
            data.setdefault("summary", "")
            data.setdefault("publish_time", "")
            return data
        except Exception as e:
            logger.error(f"[{self.name}] 解析详情页失败: {url} - {e}")
            return None

    def crawl(self, max_pages: int = None) -> int:
        """统一爬取入口，返回实际爬取数量"""
        total = max_pages or self.max_pages
        count = 0
        page_urls = set()

        logger.info(f"[{self.name}] 开始爬取 {self.label}，目标: {total} 条")

        # 从各栏目列表页采集 URL
        for start_url in self.start_urls:
            if count >= total:
                break
            logger.info(f"[{self.name}] 扫描栏目: {start_url}")
            urls = self.collect_all_urls(start_url, total - count)
            page_urls.update(urls)
            logger.info(f"[{self.name}] 栏目累计收集 {len(page_urls)} 个 URL")
            time.sleep(self.delay)

        # 逐个爬取详情页
        logger.info(f"[{self.name}] 开始爬取详情页，共 {len(page_urls)} 个 URL")
        for idx, url in enumerate(page_urls):
            if count >= total:
                break
            if page_exists(url):
                continue

            data = self.crawl_detail(url)
            if data and data.get("content", "").strip():
                page_id = save_page(
                    url=url,
                    domain=self.domain,
                    title=data.get("title", ""),
                    content=data.get("content", ""),
                    summary=data.get("summary", ""),
                    publish_time=data.get("publish_time", ""),
                    category=self.category,
                )
                if page_id:
                    count += 1
                    if count % 50 == 0:
                        logger.info(f"[{self.name}] 进度: {count}/{total}")

            time.sleep(self.delay)

        logger.info(f"[{self.name}] 爬取完成! 共爬取 {count} 条")
        return count

    def collect_all_urls(self, start_url: str, max_count: int) -> set[str]:
        """从一个起始列表页出发，遍历所有分页，收集文章 URL"""
        urls = set()
        page_num = 1

        while len(urls) < max_count:
            list_url = self.get_page_url(start_url, page_num)
            new_urls = self.extract_links_from_list(list_url)
            if not new_urls:
                break

            before = len(urls)
            urls.update(new_urls)
            logger.info(f"[{self.name}] 第 {page_num} 页: 新增 {len(urls) - before} 个URL，累计 {len(urls)}")
            page_num += 1
            time.sleep(self.delay)

        return urls

    def get_page_url(self, base_url: str, page_num: int) -> str:
        """生成分页 URL，子类可重写"""
        # 默认：page_2.html, page_3.html ...
        if page_num == 1:
            return base_url
        base = base_url.rstrip("/")
        if "?" in base_url:
            return f"{base_url}&page={page_num}"
        return f"{base}_page_{page_num}.html"
