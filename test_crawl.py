"""
测试爬虫：爬取50条新华社数据
"""
from crawler.spiders.xinhua import XinhuaSpider
from crawler.config import SPIDERS

spider = XinhuaSpider(SPIDERS[0])
count = spider.crawl(50)
print(f"完成！共爬取 {count} 条")
