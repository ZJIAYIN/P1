"""网易新闻 (news.163.com)"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class NeteaseSpider(scrapy.Spider):
    name = "netease"
    domain = "163.com"
    category = "新闻"
    start_urls = ["https://news.163.com/", "https://news.163.com/world/", "https://news.163.com/domestic/"]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"article/[A-Z0-9]+", href, re.I) or (re.search(r"/\d{4}/\d{4}/", href) and ".html" in href):
                yield scrapy.Request(urljoin(response.url, href), callback=self.parse_detail)
        for a in soup.find_all("a", href=True):
            if "page" in a.get("href", ""):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        for t in ["h1", ".post_title", ".article-title", ".title"]:
            el = soup.select_one(t) if "." in t else soup.find(t)
            if el and el.get_text(strip=True):
                item["title"] = el.get_text(strip=True)
                break
        for el in soup.select(".time, .post_time, .article-info, .date"):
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
        for sel in [".content", ".post_body", ".article-content", ".detail", "#content"]:
            el = soup.select_one(sel)
            if el:
                ps = el.find_all("p"); text = "\n".join(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
                if len(text) > 50: return text
        body = soup.find("body")
        if body:
            for t in body(["script", "style", "nav"]): t.decompose()
            lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 15]
            if lines: return "\n".join(lines)
        return ""
