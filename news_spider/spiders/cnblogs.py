"""博客园 (cnblogs.com)"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class CnblogsSpider(scrapy.Spider):
    name = "cnblogs"
    domain = "cnblogs.com"
    category = "技术博客"
    start_urls = ["https://www.cnblogs.com/", "https://www.cnblogs.com/pick/"]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            if re.search(r"cnblogs\.com/.*/p/\d+", a["href"]):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse_detail)
        for a in soup.find_all("a", href=True):
            if "page" in a.get("href", ""):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        h1 = soup.find("h1")
        item["title"] = h1.get_text(strip=True) if h1 else ""
        if not item["title"]:
            for s in [".post-title", ".entry-title"]:
                el = soup.select_one(s)
                if el: item["title"] = el.get_text(strip=True); break
        for el in soup.select(".time, .date, .post-date"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m: item["publish_time"] = m.group(); break
        content = self._extract_text(soup)
        item["content"] = content
        item["summary"] = content[:200].replace("\n", " ") if content else ""
        yield item

    @staticmethod
    def _extract_text(soup):
        for sel in [".post-body", ".article-content", ".content", ".entry-content", "#content"]:
            el = soup.select_one(sel)
            if el:
                ps = el.find_all("p")
                text = "\n".join(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
                if len(text) > 50: return text
        body = soup.find("body")
        if body:
            for t in body(["script", "style", "nav", "aside"]): t.decompose()
            lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 15]
            return "\n".join(lines) if lines else ""
        return ""
