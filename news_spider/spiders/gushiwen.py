"""古诗文网 (gushiwen.cn)"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class GushiwenSpider(scrapy.Spider):
    name = "gushiwen"
    domain = "gushiwen.cn"
    category = "文学"
    start_urls = ["https://www.gushiwen.cn/", "https://www.gushiwen.cn/shiwen/"]

    @staticmethod
    def _html(response):
        """安全获取 HTML 文本（处理 brotli 解码失败的情况）"""
        try:
            return response.text
        except AttributeError:
            return response.body.decode("utf-8", errors="ignore")

    def parse(self, response):
        soup = BeautifulSoup(self._html(response), "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"gushiwen\.cn/(shiwen|book|mingju)", href) or \
               ("view" in href and re.search(r"\d+\.aspx", href)):
                yield scrapy.Request(urljoin(response.url, href), callback=self.parse_detail)
        for a in soup.find_all("a", href=True):
            if "page" in a.get("href", ""):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        soup = BeautifulSoup(self._html(response), "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        for t in ["h1", ".title", ".son1"]:
            el = soup.select_one(t) if "." in t else soup.find(t)
            if el and el.get_text(strip=True): item["title"] = el.get_text(strip=True); break
        for sel in [".contson", ".content", ".son2"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 10:
                    item["content"] = text
                    break
        if not item.get("content"):
            body = soup.find("body")
            if body:
                for t in body(["script", "style", "nav"]): t.decompose()
                lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 10]
                item["content"] = "\n".join(lines) if lines else ""
        item.setdefault("content", "")
        item["summary"] = item["content"][:200].replace("\n", " ")
        yield item
