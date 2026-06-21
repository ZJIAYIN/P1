"""
爬虫注册表
每个 spider 写完后在这里注册
"""

from .xinhua import XinhuaSpider
from .cctv import CCTVSpider
from .people import PeopleSpider
from .netease import NeteaseSpider
from .csdn import CSDNSpider
from .thepaper import ThepaperSpider
from .cnblogs import CnblogsSpider
from .gov import GovSpider
from .douban import DoubanSpider
from .gushiwen import GushiwenSpider

SPIDER_MAP = {
    "xinhua": XinhuaSpider,
    "cctv": CCTVSpider,
    "people": PeopleSpider,
    "netease": NeteaseSpider,
    "csdn": CSDNSpider,
    "thepaper": ThepaperSpider,
    "cnblogs": CnblogsSpider,
    "gov": GovSpider,
    "douban": DoubanSpider,
    "gushiwen": GushiwenSpider,
}

# 当前启用的爬虫（先跑没问题的 8 个）
ACTIVE_SPIDERS = {
    "xinhua", "cctv", "people", "netease",
    "thepaper", "gov", "douban", "gushiwen",
}
