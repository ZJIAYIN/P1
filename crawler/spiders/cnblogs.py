"""博客园 (cnblogs.com)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class CnblogsSpider(BaseSpider):

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"cnblogs\.com/.*/p/\d+", href):
                urls.add(urljoin(base_url, href))
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {}
        h1 = soup.find("h1")
        data["title"] = h1.get_text(strip=True) if h1 else ""
        if not data["title"]:
            for sel in [".post-title", ".entry-title"]:
                el = soup.select_one(sel)
                if el:
                    data["title"] = el.get_text(strip=True)
                    break
        for el in soup.select(".time, .date, .post-date"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m:
                data["publish_time"] = m.group()
                break
        content = self._extract_text_safely(html, [
            ".post-body", ".article-content", ".content", ".entry-content", "#content"
        ])
        data["content"] = content or self._extract_all_text(html)
        return data

    def _page_url(self, base_url: str, page: int) -> str:
        if page == 1:
            return base_url
        return f"{base_url.rstrip('/')}/page/{page}"
