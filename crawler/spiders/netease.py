"""
网易新闻爬虫 (163.com / news.163.com)
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class NeteaseSpider(BaseSpider):
    """网易新闻爬虫"""

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"/\d{4}/\d{4}/", href) and re.search(r"\.html?", href):
                full = urljoin(base_url, href)
                urls.add(full)
            # 网易新闻文章 ID 格式
            elif re.search(r"article/[A-Z0-9]+", href, re.I):
                full = urljoin(base_url, href)
                urls.add(full)
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {"title": "", "content": "", "summary": "", "publish_time": ""}

        for sel in ["h1", ".post_title", ".article-title", ".title", "h2"]:
            el = soup.select_one(sel) if "." in sel else soup.find(sel)
            if el:
                t = el.get_text(strip=True)
                if len(t) > 5:
                    data["title"] = t
                    break

        for sel in [".time", ".post_time", ".article-info", ".source", ".date"]:
            el = soup.select_one(sel)
            if el:
                m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
                if m:
                    data["publish_time"] = m.group()
                    break

        for sel in [".content", ".post_body", ".article-content", ".detail", "#content", ".text"]:
            el = soup.select_one(sel)
            if el:
                ps = el.find_all("p")
                content = "\n".join(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
                if len(content) > 50:
                    data["content"] = content
                    break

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
        return f"{base_url.rstrip('/')}/page_{page_num}.html"
