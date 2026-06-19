"""
中国政府网爬虫 (www.gov.cn)
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class GovSpider(BaseSpider):
    """中国政府网爬虫"""

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"gov\.cn.*\d{4,}/\d+/", href) and re.search(r"\.(s?html?|shtm)", href):
                full = urljoin(base_url, href)
                urls.add(full)
            elif re.search(r"content.*\d+", href, re.I):
                full = urljoin(base_url, href)
                if "gov" in full:
                    urls.add(full)
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {"title": "", "content": "", "summary": "", "publish_time": ""}

        for sel in ["h1", ".title", ".article-title", ".bt"]:
            el = soup.select_one(sel) if "." in sel else soup.find(sel)
            if el:
                t = el.get_text(strip=True)
                if len(t) > 5:
                    data["title"] = t
                    break

        for sel in [".time", ".date", ".info", ".source", ".article-info"]:
            el = soup.select_one(sel)
            if el:
                m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
                if m:
                    data["publish_time"] = m.group()
                    break

        for sel in [".content", ".article-content", ".text", ".con", "#content", ".news-content"]:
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
        return f"{base_url.rstrip('/')}/index{page_num}.html"
