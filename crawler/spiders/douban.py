"""
豆瓣电影爬虫 (movie.douban.com)
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class DoubanSpider(BaseSpider):
    """豆瓣电影爬虫"""

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"movie\.douban\.com/subject/\d+", href):
                full = urljoin(base_url, href)
                urls.add(full)
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {"title": "", "content": "", "summary": "", "publish_time": ""}

        title = soup.find("h1")
        if title:
            data["title"] = title.get_text(strip=True)
        if not data["title"]:
            el = soup.select_one(".title")
            if el:
                data["title"] = el.get_text(strip=True)

        # 豆瓣电影简介作为正文
        for sel in ["#link-report .review", "#link-report", ".review-content", ".intro", "[property='v:summary']"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 20:
                    data["content"] = text
                    break

        # 如果没找到，尝试取豆瓣简介
        if not data["content"]:
            el = soup.select_one("span[property='v:summary']")
            if el:
                data["content"] = el.get_text(strip=True)

        # 影评/短评作为补充内容
        if not data["content"] or len(data["content"]) < 50:
            reviews = soup.select(".comment-content, .review-content, .short-content")
            texts = [r.get_text(strip=True) for r in reviews[:5]]
            if texts:
                data["content"] = "\n".join(texts)

        if not data["content"]:
            body = soup.find("body")
            if body:
                for t in body(["script", "style", "nav"]):
                    t.decompose()
                lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 15]
                if lines:
                    data["content"] = "\n".join(lines)

        if data["content"]:
            data["summary"] = data["content"][:200].replace("\n", " ")
        return data

    def get_page_url(self, base_url: str, page_num: int) -> str:
        if page_num == 1:
            return base_url
        base = base_url.rstrip("/")
        if "?" in base:
            return f"{base}&start={(page_num - 1) * 25}"
        return f"{base}?start={(page_num - 1) * 25}"
