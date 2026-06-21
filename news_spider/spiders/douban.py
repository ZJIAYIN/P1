"""豆瓣电影 (movie.douban.com)"""
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class DoubanSpider(scrapy.Spider):
    name = "douban"
    domain = "movie.douban.com"
    category = "影评"
    start_urls = ["https://movie.douban.com/top250"]

    def parse(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        for a in soup.find_all("a", href=True):
            if re.search(r"movie\.douban\.com/subject/\d+", a["href"]):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse_detail)
        # 翻页
        next_p = soup.select_one(".next a")
        if next_p and next_p.get("href"):
            yield scrapy.Request(urljoin(response.url, next_p["href"]), callback=self.parse)

    def parse_detail(self, response):
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)
        h1 = soup.find("h1")
        item["title"] = h1.get_text(strip=True) if h1 else ""

        for sel in ["#link-report .review", "#link-report", "[property='v:summary']"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 20:
                    item["content"] = text
                    break

        if not item.get("content") or len(item["content"]) < 50:
            comments = [r.get_text(strip=True) for r in soup.select(".comment-content, .short-content")[:5]]
            if comments:
                item["content"] = "\n".join(comments)

        if not item.get("content"):
            item["content"] = ""
        item["summary"] = item["content"][:200].replace("\n", " ")
        yield item
