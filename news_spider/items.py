"""
Scrapy Item 定义
对应 pages 表的字段
"""

import scrapy


class NewsItem(scrapy.Item):
    """文章数据项"""
    url = scrapy.Field()          # 文章 URL
    domain = scrapy.Field()       # 域名 (来源)
    title = scrapy.Field()        # 标题
    content = scrapy.Field()      # 正文
    summary = scrapy.Field()      # 摘要
    publish_time = scrapy.Field() # 发布时间
    category = scrapy.Field()     # 分类
