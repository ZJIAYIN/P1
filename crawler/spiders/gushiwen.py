"""
古诗文网爬虫 (gushiwen.cn)
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class GushiwenSpider(BaseSpider):
    """古诗文网爬虫"""

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"gushiwen\.cn/shiwenv_\w+\.aspx", href):
                full = urljoin(base_url, href)
                urls.add(full)
            elif re.search(r"gushiwen\.cn/(shiwen|book|mingju)", href):
                full = urljoin(base_url, href)
                urls.add(full)
            elif "view" in href and re.search(r"\d+\.aspx", href):
                full = urljoin(base_url, href)
                urls.add(full)
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {"title": "", "content": "", "summary": "", "publish_time": ""}

        for sel in ["h1", ".title", ".son1"]:
            el = soup.select_one(sel) if "." in sel else soup.find(sel)
            if el:
                t = el.get_text(strip=True)
                if len(t) > 2:
                    data["title"] = t
                    break

        for sel in [".contson", ".content", ".son2", ".article-content"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 20:
                    data["content"] = text
                    break

        if not data["content"]:
            body = soup.find("body")
            if body:
                for t in body(["script", "style", "nav"]):
                    t.decompose()
                lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 10]
                if lines:
                    data["content"] = "\n".join(lines)

        if data["content"]:
            data["summary"] = data["content"][:200].replace("\n", " ")
        return data

    def get_page_url(self, base_url: str, page_num: int) -> str:
        if page_num == 1:
            return base_url
        return f"{base_url.rstrip('/')}?page={page_num}"
