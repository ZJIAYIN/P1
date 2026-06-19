"""
新华社爬虫 (xinhuanet.com)
- 新闻列表页 → 文章链接
- 文章详情页 → 标题/正文/时间
- 全静态页面，URL 格式规整
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from crawler.base_spider import BaseSpider


class XinhuaSpider(BaseSpider):
    """新华社爬虫"""

    def parse_list(self, html: str, base_url: str) -> list[str]:
        """从列表页提取文章 URL"""
        soup = BeautifulSoup(html, "lxml")
        urls = set()

        # 新华社多种列表结构
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            # 文章 URL 特征: 包含日期路径如 /2025-06/19/c_...
            if re.search(r"/\d{4}-\d{2}/\d{2}/c_\d+\.htm", href):
                full_url = urljoin(base_url, href)
                urls.add(full_url)

        return list(urls)

    def parse_detail(self, html: str, url: str) -> dict:
        """从详情页提取文章信息"""
        soup = BeautifulSoup(html, "lxml")
        data = {"title": "", "content": "", "summary": "", "publish_time": ""}

        # 标题
        title_tag = soup.find("h1")
        if title_tag:
            data["title"] = title_tag.get_text(strip=True)

        # 没有 h1 尝试其他标签
        if not data["title"]:
            for tag in ["h2", ".article-title", ".title"]:
                el = soup.select_one(tag) if "." in tag else soup.find(tag)
                if el:
                    data["title"] = el.get_text(strip=True)
                    break

        # 发布时间
        time_selectors = [
            ".time", ".info-time", ".source", ".date",
            ".head-info span", ".article-info .time",
        ]
        for sel in time_selectors:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True)
                # 匹配日期 2025-06-19 或 2025年06月19日
                date_match = re.search(
                    r"(\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?)", text
                )
                if date_match:
                    data["publish_time"] = date_match.group(1)
                    break

        # 正文 - 多个可能的选择器
        content_selectors = [
            "#detailContent", ".content", ".article-content",
            ".main-content", ".text", ".con_text",
            ".article-content p", ".detail-content",
        ]
        for sel in content_selectors:
            el = soup.select_one(sel)
            if el:
                paragraphs = el.find_all("p") if el.name == "p" else el.select("p")
                if paragraphs:
                    content = "\n".join(
                        p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
                    )
                else:
                    content = el.get_text(strip=True, separator="\n")
                if len(content) > 50:
                    data["content"] = content
                    break

        # 如果都没找到，尝试获取 body 下的所有文本
        if not data["content"]:
            body = soup.find("body")
            if body:
                # 移除 script 和 style
                for tag in body(["script", "style", "nav", "footer"]):
                    tag.decompose()
                text = body.get_text(strip=True, separator="\n")
                lines = [l.strip() for l in text.split("\n") if len(l.strip()) > 10]
                if lines:
                    data["content"] = "\n".join(lines)

        # 摘要 - 取前 200 字
        if data["content"]:
            data["summary"] = data["content"][:200].replace("\n", " ")

        return data

    def get_page_url(self, base_url: str, page_num: int) -> str:
        """新华社的分页格式"""
        if page_num == 1:
            return base_url
        base = base_url.rstrip("/")
        # 尝试不同分页格式
        return f"{base}/page_{page_num}.html"
