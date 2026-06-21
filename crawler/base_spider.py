"""
爬虫基类
健壮性优先：SSL 容错、异常隔离、逐条保护
"""

import time
import logging
import requests
from abc import ABC, abstractmethod
from bs4 import BeautifulSoup
from crawler.storage import save_page, page_exists
from crawler.config import REQUEST_CONFIG

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("Spider")


class BaseSpider(ABC):
    """爬虫基类——所有网站爬虫继承此类"""

    def __init__(self, config: dict):
        self.name = config["name"]
        self.domain = config["domain"]
        self.label = config["label"]
        self.start_urls = config["start_urls"]
        self.category = config.get("category", "")
        self.max_pages = config.get("max_pages", 10000)
        self.delay = REQUEST_CONFIG["delay"]
        self.timeout = REQUEST_CONFIG["timeout"]
        self.max_retries = REQUEST_CONFIG["max_retries"]

        # Session：不设 retry adapter（自己在 fetch 里控制重试）
        self.session = requests.Session()
        self.session.headers.update(REQUEST_CONFIG["headers"])
        self.session.verify = False  # 关闭 SSL 验证避免各种握手问题
        self.session.trust_env = False  # 忽略系统代理设置

    # ────────────── 子类必须实现 ──────────────

    @abstractmethod
    def parse_list(self, html: str, base_url: str) -> list[str]:
        """列表页 → 文章 URL 列表"""
        ...

    @abstractmethod
    def parse_detail(self, html: str, url: str) -> dict:
        """详情页 → {title, content, publish_time}"""
        ...

    # ────────────── 工具方法 ──────────────

    def _send_request(self, url: str, headers: dict = None) -> str | None:
        """发送 GET 请求，返回 HTML；失败返回 None"""
        for attempt in range(1, self.max_retries + 2):
            try:
                resp = self.session.get(
                    url,
                    timeout=self.timeout,
                    headers=headers or {},
                )
                resp.encoding = resp.apparent_encoding
                if resp.status_code == 200:
                    return resp.text
                # 非 200 直接放弃（不重试，避免被 ban）
                if attempt == 1:
                    logger.warning(f"[{self.name}] HTTP {resp.status_code}: {url}")
                return None
            except Exception as e:
                logger.warning(f"[{self.name}] 请求失败({attempt}/{self.max_retries+1}): {url[:60]} - {type(e).__name__}")
                if attempt <= self.max_retries:
                    time.sleep(1)
        return None

    def _extract_text_safely(self, html: str, selectors: list[str], min_len: int = 50) -> str:
        """按选择器列表依次尝试提取文本"""
        soup = BeautifulSoup(html, "lxml")
        for sel in selectors:
            el = soup.select_one(sel)
            if el:
                ps = el.find_all("p")
                text = "\n".join(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
                if not text:
                    text = el.get_text(strip=True, separator="\n")
                if len(text) >= min_len:
                    return text
        return ""

    def _extract_all_text(self, html: str, min_len: int = 15) -> str:
        """兜底方案：提取 body 所有可见文本"""
        soup = BeautifulSoup(html, "lxml")
        body = soup.find("body")
        if not body:
            return ""
        for t in body(["script", "style", "nav", "footer", "aside", "header"]):
            t.decompose()
        lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > min_len]
        return "\n".join(lines)

    # ────────────── 爬取逻辑 ──────────────

    def fetch_list(self, url: str) -> list[str]:
        """获取列表页的 URL 列表"""
        html = self._send_request(url, {"Referer": self.start_urls[0]})
        if not html:
            return []
        try:
            return self.parse_list(html, url)
        except Exception as e:
            logger.error(f"[{self.name}] 解析列表页异常: {url} - {e}")
            return []

    def fetch_detail(self, url: str) -> dict | None:
        """获取单篇文章详情"""
        html = self._send_request(url, {"Referer": url})
        if not html:
            return None
        try:
            data = self.parse_detail(html, url)
            # 补全缺失字段
            data.setdefault("title", data.get("title", "") or "")
            data.setdefault("content", data.get("content", "") or "")
            data.setdefault("summary", data.get("content", "")[:200].replace("\n", " "))
            data.setdefault("publish_time", data.get("publish_time", "") or "")
            return data
        except Exception as e:
            logger.error(f"[{self.name}] 解析详情异常: {url} - {e}")
            return None

    def crawl(self, max_pages: int = None) -> int:
        """
        爬取主入口
        返回成功爬取并入库的数量
        """
        total = max_pages or self.max_pages
        count = 0
        all_urls = set()

        logger.info(f"[{self.name}] 开始爬取 {self.label}，目标 {total} 条")

        # 1. 收集所有目标 URL
        for start_url in self.start_urls:
            if count >= total:
                break
            logger.info(f"[{self.name}] 扫描栏目: {start_url}")
            try:
                urls = self._collect_urls(start_url, total)
                all_urls.update(urls)
                logger.info(f"[{self.name}] 已收集 {len(all_urls)} 个 URL")
            except Exception as e:
                logger.warning(f"[{self.name}] 栏目扫描异常: {start_url} - {e}")
            time.sleep(self.delay)

        logger.info(f"[{self.name}] 开始下载详情，共 {len(all_urls)} 个 URL")

        # 2. 逐条下载（每条都 try，互不影响）
        for url in all_urls:
            if count >= total:
                break
            if page_exists(url):
                continue

            data = self.fetch_detail(url)
            if data and len(data.get("content", "")) > 20:
                try:
                    pid = save_page(
                        url=url,
                        domain=self.domain,
                        title=data["title"],
                        content=data["content"],
                        summary=data.get("summary", ""),
                        publish_time=data.get("publish_time", ""),
                        category=self.category,
                    )
                    if pid:
                        count += 1
                        if count % 50 == 0:
                            logger.info(f"[{self.name}] 进度 {count}/{total}")
                except Exception as e:
                    logger.warning(f"[{self.name}] 入库失败: {url[:60]} - {e}")
            else:
                # 内容太短不计入成功
                pass

            time.sleep(self.delay)

        logger.info(f"[{self.name}] 完成！共爬取 {count} 条")
        return count

    def _collect_urls(self, start_url: str, max_count: int) -> set[str]:
        """遍历分页收集文章 URL"""
        urls = set()
        page = 1
        while len(urls) < max_count:
            list_url = self._page_url(start_url, page)
            new = self.fetch_list(list_url)
            if not new:
                break
            old_len = len(urls)
            urls.update(new)
            logger.info(f"[{self.name}]  第{page}页 +{len(urls)-old_len} 条")
            page += 1
            time.sleep(self.delay)
        return urls

    def _page_url(self, base_url: str, page: int) -> str:
        """分页 URL（子类可重写）"""
        if page == 1:
            return base_url
        base = base_url.rstrip("/")
        return f"{base}?page={page}" if "?" in base else f"{base}_{page}.html"
