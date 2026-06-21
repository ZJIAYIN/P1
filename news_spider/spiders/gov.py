"""中国政府网 (www.gov.cn)"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class GovSpider(scrapy.Spider):
    name = "gov"
    domain = "www.gov.cn"
    category = "政策"
    start_urls = ["https://www.gov.cn/zhengce/", "https://www.gov.cn/xinwen/"]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"gov\.cn.*\d{4,}/\d+/", href) and re.search(r"\.(s?html?|shtm)", href):
                yield scrapy.Request(urljoin(response.url, href), callback=self.parse_detail)
        for a in soup.find_all("a", href=True):
            if "page" in a.get("href", ""):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        for t in ["h1", ".title", ".article-title", ".bt"]:
            el = soup.select_one(t) if "." in t else soup.find(t)
            if el and el.get_text(strip=True): item["title"] = el.get_text(strip=True); break
        for el in soup.select(".time, .date, .info"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m: item["publish_time"] = m.group(); break
        content = self._extract_text(soup)
        item["content"] = content
        item["summary"] = content[:200].replace("\n", " ") if content else ""
        yield item

    @staticmethod
    def _extract_text(soup):
        for sel in [".content", ".article-content", ".text", ".con", "#content", ".news-content"]:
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
