"""
新华社爬虫 (xinhuanet.com)
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class XinhuaSpider(BaseSpider):

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/\d{4}-\d{2}/\d{2}/c_\d+\.htm", href):
                urls.add(urljoin(base_url, href))
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {}

        # 标题
        h1 = soup.find("h1")
        data["title"] = h1.get_text(strip=True) if h1 else ""

        # 时间
        for el in soup.select(".time, .info-time, .date"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m:
                data["publish_time"] = m.group()
                break

        # 正文
        content = self._extract_text_safely(html, [
            "#detailContent", ".content", ".article-content",
            ".main-content", ".detail-content",
        ])
        if not content:
            content = self._extract_all_text(html)
        data["content"] = content

        return data
