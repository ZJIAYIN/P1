"""人民网 (people.com.cn)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class PeopleSpider(BaseSpider):

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/n\d+/\d{4}/\d{4}/", href):
                urls.add(urljoin(base_url, href))
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {}
        for sel in ["h1", ".article-tit", ".title"]:
            el = soup.select_one(sel) if "." in sel else soup.find(sel)
            if el and el.get_text(strip=True):
                data["title"] = el.get_text(strip=True)
                break
        for el in soup.select(".date, .time, .info, .source"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m:
                data["publish_time"] = m.group()
                break
        content = self._extract_text_safely(html, [
            ".article-content", ".content", ".text", ".con", "#content", ".article"
        ])
        data["content"] = content or self._extract_all_text(html)
        return data
