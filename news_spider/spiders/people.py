"""人民网 (people.com.cn)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class PeopleSpider(scrapy.Spider):
    name = "people"
    domain = "people.com.cn"
    category = "新闻"
    start_urls = [
        "http://www.people.com.cn/",
        "http://politics.people.com.cn/",
        "http://finance.people.com.cn/",
    ]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/n\d+/\d{4}/\d{4}/", href):
                yield scrapy.Request(urljoin(response.url, href), callback=self.parse_detail)
        # 翻页
        for a in soup.find_all("a", href=True):
            if re.search(r"(page|index)=\d+", a["href"]):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        for tag in ["h1", ".article-tit", ".title"]:
            el = soup.select_one(tag) if "." in tag else soup.find(tag)
            if el and el.get_text(strip=True):
                item["title"] = el.get_text(strip=True)
                break
        for el in soup.select(".date, .time, .info, .source"):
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
        for sel in [".article-content", ".content", ".text", ".con", "#content"]:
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
