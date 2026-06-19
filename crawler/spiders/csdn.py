"""
CSDN 博客爬虫 (blog.csdn.net)
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class CSDNSpider(BaseSpider):
    """CSDN 博客爬虫"""

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"blog\.csdn\.net/.*/article/details/\d+", href):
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

        for sel in [".time", ".date", ".article-info .time"]:
            el = soup.select_one(sel)
            if el:
                m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
                if m:
                    data["publish_time"] = m.group()
                    break

        for sel in ["#content", ".article_content", ".blog-content", ".markdown_views", ".content"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 50:
                    data["content"] = text
                    break

        if not data["content"]:
            body = soup.find("body")
            if body:
                for t in body(["script", "style", "nav", "aside"]):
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
        return f"{base_url.rstrip('/')}?page={page_num}"
