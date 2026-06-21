"""古诗文网 (gushiwen.cn)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class GushiwenSpider(BaseSpider):

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"gushiwen\.cn/(shiwen|book|mingju)", href) or \
               ("view" in href and re.search(r"\d+\.aspx", href)):
                urls.add(urljoin(base_url, href))
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {}
        for sel in ["h1", ".title", ".son1"]:
            el = soup.select_one(sel) if "." in sel else soup.find(sel)
            if el and el.get_text(strip=True):
                data["title"] = el.get_text(strip=True)
                break
        content = self._extract_text_safely(html, [
            ".contson", ".content", ".son2", ".article-content"
        ], min_len=10)
        data["content"] = content or self._extract_all_text(html, min_len=10)
        return data
