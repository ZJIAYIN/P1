"""央视网 (cctv.com)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class CCTVSpider(BaseSpider):

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "ART" in href and re.search(r"/\d{4}/\d{2}/\d{2}/", href):
                urls.add(urljoin(base_url, href))
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {}
        h1 = soup.find("h1")
        data["title"] = h1.get_text(strip=True) if h1 else ""
        for el in soup.select(".time, .date, .info-time"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m:
                data["publish_time"] = m.group()
                break
        content = self._extract_text_safely(html, [
            ".content", ".article-content", ".detail-content", "#content", ".text", ".con"
        ])
        data["content"] = content or self._extract_all_text(html)
        return data
