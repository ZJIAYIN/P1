"""CSDN (blog.csdn.net)"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class CSDNSpider(scrapy.Spider):
    name = "csdn"
    domain = "blog.csdn.net"
    category = "技术博客"
    start_urls = [
        "https://blog.csdn.net/nav/python", "https://blog.csdn.net/nav/java",
        "https://blog.csdn.net/nav/ai", "https://blog.csdn.net/nav/web",
    ]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            if re.search(r"blog\.csdn\.net/.*/article/details/\d+", a["href"]):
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
        for el in soup.select(".time, .date"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m: item["publish_time"] = m.group(); break
        content = self._extract_text(soup)
        item["content"] = content
        item["summary"] = content[:200].replace("\n", " ") if content else ""
        yield item

    @staticmethod
    def _extract_text(soup):
        for sel in ["#content", ".article_content", ".blog-content", ".markdown_views"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 50: return text
        body = soup.find("body")
        if body:
            for t in body(["script", "style", "nav", "aside"]): t.decompose()
            lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 15]
            if lines: return "\n".join(lines)
        return ""
