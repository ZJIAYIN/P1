"""央视网 (cctv.com)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class CCTVSpider(scrapy.Spider):
    name = "cctv"
    domain = "cctv.com"
    category = "新闻"
    start_urls = [
        "https://news.cctv.com/",
        "https://news.cctv.com/china/",
        "https://news.cctv.com/world/",
    ]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "ART" in href and re.search(r"/\d{4}/\d{2}/\d{2}/", href):
                yield scrapy.Request(urljoin(response.url, href), callback=self.parse_detail)

        for a in soup.find_all("a", href=True):
            if "page" in a.get("href", ""):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        h1 = soup.find("h1")
        item["title"] = h1.get_text(strip=True) if h1 else ""
        for el in soup.select(".time, .date, .info-time"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m:
                item["publish_time"] = m.group()
                break
        content = self._extract_text(soup)
        item["content"] = content
        item["summary"] = content[:200].replace("\n", " ") if content else ""
        yield item

    @staticmethod
    def _extract_text(soup):
        for sel in [".content", ".article-content", ".detail-content", "#content", ".text"]:
            el = soup.select_one(sel)
            if el:
                ps = el.find_all("p")
                text = "\n".join(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
                if len(text) > 50:
                    return text
        body = soup.find("body")
        if body:
            for t in body(["script", "style", "nav"]):
                t.decompose()
            lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 15]
            if lines:
                return "\n".join(lines)
        return ""
