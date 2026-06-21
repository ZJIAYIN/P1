"""
Scrapy 配置文件
集中管理所有反爬策略与爬虫行为
"""

# ──────── 基础 ────────
BOT_NAME = "news_spider"
SPIDER_MODULES = ["news_spider.spiders"]
NEWSPIDER_MODULE = "news_spider.spiders"

# ──────── 并发控制 ────────
CONCURRENT_REQUESTS = 8
CONCURRENT_REQUESTS_PER_DOMAIN = 4
CONCURRENT_REQUESTS_PER_IP = 0  # 0 = 不限制

# ──────── 请求延迟 ────────
DOWNLOAD_DELAY = 0.8
RANDOMIZE_DOWNLOAD_DELAY = True  # 在 0.5~1.5 倍之间随机

# ──────── AutoThrottle（自动调速反爬）─
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1.0
AUTOTHROTTLE_MAX_DELAY = 30.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 4.0
AUTOTHROTTLE_DEBUG = False

# ──────── 请求重试 ────────
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# ──────── 下载超时 ────────
DOWNLOAD_TIMEOUT = 15

# ──────── Cookies ────────
COOKIES_ENABLED = True
COOKIES_DEBUG = False

# ──────── 重定向 ────────
REDIRECT_ENABLED = True
REDIRECT_MAX_TIMES = 5

# ──────── 去重 ────────
DUPEFILTER_CLASS = "scrapy.dupefilters.RFPDupeFilter"

# ──────── 默认请求头 ────────
DEFAULT_REQUEST_HEADERS = {
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,image/apng,*/*;q=0.8"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
}

# ──────── User-Agent ────────
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

# ──────── 下载中间件 ────────
DOWNLOADER_MIDDLEWARES = {
    "news_spider.middlewares.RotateUserAgentMiddleware": 400,
    # "news_spider.middlewares.ProxyMiddleware": 600,  # 需要时开启
}

# ──────── Item Pipeline ────────
ITEM_PIPELINES = {
    "news_spider.pipelines.SqlitePipeline": 300,
}

# ──────── 日志 ────────
LOG_LEVEL = "INFO"
LOG_ENABLED = True

# ──────── 扩展 ────────
EXTENSIONS = {
    "scrapy.extensions.telnet.TelnetConsole": None,
}

# ──────── 断点续爬 ────────
# JOBDIR = "data/jobs/爬虫名"  # 启动时传入，如 -s JOBDIR=data/jobs/xinhua
