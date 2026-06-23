"""
央视网爬虫 (cctv.com)

爬取目标：https://news.cctv.com/ 及其子栏目（国内/国际）
页面特征：
  - 列表页：包含带 "ART" 标识和日期路径的文章链接
  - 详情页：文章正文通常包含在 .content 或 .article-content 等容器中
  - 分页：通过 URL 中的 page 参数翻页

反爬注意事项：
  - 无特殊反爬限制，正常设置 User-Agent 即可
  - AutoThrottle 自动调速防止被限流
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import scrapy
from news_spider.items import NewsItem


class CCTVSpider(scrapy.Spider):
    """央视网爬虫 —— 提取央视新闻的文章标题、正文和发布时间。"""

    name = "cctv"
    domain = "cctv.com"
    category = "新闻"
    start_urls = [
        "https://news.cctv.com/",
        "https://news.cctv.com/china/",
        "https://news.cctv.com/world/",
    ]

    def parse(self, response):
        """
        解析列表页，提取文章链接并翻页。

        从当前列表页中匹配所有符合央视网文章 URL 特征的链接，
        对每个链接发起详情页请求；同时找到"下一页"链接继续遍历。

        Args:
            response: Scrapy 下载器返回的列表页响应对象

        Yields:
            scrapy.Request: 文章详情页请求或下一页列表页请求
        """
        soup = BeautifulSoup(response.text, "lxml")
        # 提取所有包含 "ART" 标识和日期路径的文章链接
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "ART" in href and re.search(r"/\d{4}/\d{2}/\d{2}/", href):
                yield scrapy.Request(urljoin(response.url, href), callback=self.parse_detail)

        # 翻页：找到第一个包含 page 的链接继续
        for a in soup.find_all("a", href=True):
            if "page" in a.get("href", ""):
                yield scrapy.Request(urljoin(response.url, a["href"]), callback=self.parse)
                break

    def parse_detail(self, response):
        """
        解析文章详情页，提取标题、正文、发布时间。

        使用 BeautifulSoup 解析 HTML，通过多级 CSS 选择器
        依次尝试定位正文容器。如果全部失败则回退到提取 body 所有可见文本。

        Args:
            response: Scrapy 下载器返回的详情页响应对象

        Yields:
            NewsItem: 包含 url / domain / title / content / summary / publish_time
        """
        soup = BeautifulSoup(response.text, "lxml")
        item = NewsItem(url=response.url, domain=self.domain, category=self.category)

        # ---- 提取标题 ----
        h1 = soup.find("h1")
        item["title"] = h1.get_text(strip=True) if h1 else ""

        # ---- 提取发布时间 ----
        for el in soup.select(".time, .date, .info-time"):
            m = re.search(r"\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?", el.get_text())
            if m:
                item["publish_time"] = m.group()
                break

        # ---- 提取正文（多选择器兜底） ----
        content = self._extract_text(soup)
        item["content"] = content
        item["summary"] = content[:200].replace("\n", " ") if content else ""
        yield item

    @staticmethod
    def _extract_text(soup) -> str:
        """
        从 BeautifulSoup 对象中提取文章正文。

        按优先级尝试多个 CSS 选择器（央视网常见的正文容器类名），
        全部失败则提取 body 下所有 >15 字符的可见文本行。

        Args:
            soup: BeautifulSoup 解析后的页面对象

        Returns:
            str: 提取到的文章正文，为空表示提取失败
        """
        for sel in [".content", ".article-content", ".detail-content", "#content", ".text"]:
            el = soup.select_one(sel)
            if el:
                ps = el.find_all("p")
                text = "\n".join(p.get_text(strip=True) for p in ps if p.get_text(strip=True))
                if len(text) > 50:
                    return text
        # 兜底：提取 body 所有可见文本
        body = soup.find("body")
        if body:
            for t in body(["script", "style", "nav"]):
                t.decompose()
            lines = [l.strip() for l in body.get_text().split("\n") if len(l.strip()) > 15]
            if lines:
                return "\n".join(lines)
        return ""
