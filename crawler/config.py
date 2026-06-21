"""
爬虫配置模块
集中管理所有爬虫的目标网站配置
"""

SPIDERS = [
    {
        "name": "xinhua",
        "domain": "xinhuanet.com",
        "label": "新华社",
        "start_urls": [
            "https://www.xinhuanet.com/politics/",
            "https://www.xinhuanet.com/tech/",
            "https://www.xinhuanet.com/fortune/",
            "https://www.xinhuanet.com/world/",
        ],
        "category": "新闻",
        "max_pages": 30000,
    },
    {
        "name": "cctv",
        "domain": "cctv.com",
        "label": "央视网",
        "start_urls": [
            "https://news.cctv.com/",
            "https://news.cctv.com/china/",
            "https://news.cctv.com/world/",
        ],
        "category": "新闻",
        "max_pages": 25000,
    },
    {
        "name": "people",
        "domain": "people.com.cn",
        "label": "人民网",
        "start_urls": [
            "http://www.people.com.cn/",
            "http://politics.people.com.cn/",
            "http://finance.people.com.cn/",
        ],
        "category": "新闻",
        "max_pages": 25000,
    },
    {
        "name": "netease",
        "domain": "163.com",
        "label": "网易新闻",
        "start_urls": [
            "https://news.163.com/",
            "https://news.163.com/world/",
            "https://news.163.com/domestic/",
        ],
        "category": "新闻",
        "max_pages": 25000,
    },
    {
        "name": "csdn",
        "domain": "blog.csdn.net",
        "label": "CSDN",
        "start_urls": [
            "https://blog.csdn.net/nav/python",
            "https://blog.csdn.net/nav/java",
            "https://blog.csdn.net/nav/ai",
            "https://blog.csdn.net/nav/web",
        ],
        "category": "技术博客",
        "max_pages": 30000,
    },
    {
        "name": "thepaper",
        "domain": "thepaper.cn",
        "label": "澎湃新闻",
        "start_urls": [
            "https://www.thepaper.cn/",
            "https://www.thepaper.cn/news/",
        ],
        "category": "新闻",
        "max_pages": 25000,
    },
    {
        "name": "cnblogs",
        "domain": "cnblogs.com",
        "label": "博客园",
        "start_urls": [
            "https://www.cnblogs.com/",
            "https://www.cnblogs.com/pick/",
        ],
        "category": "技术博客",
        "max_pages": 15000,
    },
    {
        "name": "gov",
        "domain": "www.gov.cn",
        "label": "中国政府网",
        "start_urls": [
            "https://www.gov.cn/zhengce/",
            "https://www.gov.cn/xinwen/",
        ],
        "category": "政策",
        "max_pages": 15000,
    },
    {
        "name": "douban",
        "domain": "movie.douban.com",
        "label": "豆瓣电影",
        "start_urls": [
            "https://movie.douban.com/chart",
            "https://movie.douban.com/top250",
        ],
        "category": "影评",
        "max_pages": 15000,
    },
    {
        "name": "gushiwen",
        "domain": "gushiwen.cn",
        "label": "古诗文网",
        "start_urls": [
            "https://www.gushiwen.cn/",
            "https://www.gushiwen.cn/shiwen/",
        ],
        "category": "文学",
        "max_pages": 10000,
    },
]

# HTTP 请求配置
REQUEST_CONFIG = {
    "timeout": 15,
    "headers": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,"
                  "image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    },
    "delay": 0.8,  # 请求间隔（秒）
    "max_retries": 3,
}
