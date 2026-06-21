"""豆瓣电影 (movie.douban.com)"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class DoubanSpider(BaseSpider):

    def parse_list(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if re.search(r"movie\.douban\.com/subject/\d+", href):
                urls.add(urljoin(base_url, href))
        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "lxml")
        data = {}
        h1 = soup.find("h1")
        data["title"] = h1.get_text(strip=True) if h1 else ""

        for sel in [".review-content", "#link-report", "#link-report .review", "[property='v:summary']"]:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True, separator="\n")
                if len(text) > 20:
                    data["content"] = text
                    break

        # 取短评作补充
        if not data.get("content") or len(data["content"]) < 50:
            comments = [r.get_text(strip=True) for r in soup.select(".comment-content, .short-content")[:5]]
            if comments:
                data["content"] = "\n".join(comments)

        data.setdefault("content", self._extract_all_text(html))
        return data

    def _page_url(self, base_url: str, page: int) -> str:
        if page == 1:
            return base_url
        return f"{base_url.rstrip('/')}?start={(page - 1) * 25}"
