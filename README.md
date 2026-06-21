# P1 文本采集与分析平台

综合性文本采集、分词、分析与可视化平台。

## 📋 功能概览

| 模块 | 功能 |
|------|------|
| 🕷️ **爬虫** | Scrapy 异步并发采集 10+ 网站，目标 20 万+ 网页 |
| 🔤 **分词** | jieba / pynlpir(中科院NLPIR) / snownlp 三种分词算法对比 |
| 🔴 **敏感检测** | 分级敏感词库加权评分 |
| 😊 **情感分析** | 情感词典 + 否定词/程度副词规则 |
| ⚠️ **不良信息检测** | 关键词 + 统计特征综合评分 |
| 📊 **交互应用** | Streamlit 多页面可视化平台 |

## 🚀 快速开始

### 1. 环境配置

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 数据库初始化

```bash
python init_db.py
```

### 3. 运行爬虫

```bash
# 查看可用爬虫
python run_crawl.py --list

# 测试爬取（每站 20 条）
python run_crawl.py --limit 20

# 全量采集（启用 8 个爬虫，并发运行）
python run_crawl.py

# 单站测试
python run_crawl.py --name xinhua --limit 50
```

### 4. 分词与分析

```bash
# 对已爬取的数据进行分词和分析
python run_pipeline.py --no-crawl
```

### 5. 启动 Streamlit 交互应用

```bash
streamlit run app/main.py
```

## 📁 项目结构

```
P1/
├── news_spider/                # Scrapy 爬虫项目
│   ├── spiders/                # 10 个网站爬虫
│   │   ├── xinhua.py          # 新华社
│   │   ├── cctv.py            # 央视网
│   │   ├── people.py          # 人民网
│   │   ├── netease.py         # 网易新闻
│   │   ├── csdn.py            # CSDN
│   │   ├── thepaper.py        # 澎湃新闻
│   │   ├── cnblogs.py         # 博客园
│   │   ├── gov.py             # 中国政府网
│   │   ├── douban.py          # 豆瓣电影
│   │   └── gushiwen.py        # 古诗文网
│   ├── items.py               # 数据模型
│   ├── pipelines.py           # SQLite 存储管道
│   ├── middlewares.py         # UA 轮换中间件
│   └── settings.py            # 反爬配置中心
├── crawler/
│   └── storage.py              # 数据库操作（被 pipeline 复用）
├── analysis/                   # 分析模块
│   ├── tokenizer/              # 3 种分词器
│   │   ├── jieba_tokenizer.py
│   │   ├── pynlpir_tokenizer.py
│   │   └── snownlp_tokenizer.py
│   ├── sensitive.py            # 敏感检测
│   ├── sentiment.py            # 情感分析
│   └── abuse_detector.py       # 不良信息检测
├── app/                        # Streamlit 应用
│   ├── main.py                 # 首页
│   └── pages/
│       ├── 01_EDA.py           # EDA 可视化
│       ├── 02_tokenizer.py     # 分词对比
│       ├── 03_sentiment.py     # 情感分析
│       └── 04_detection.py     # 敏感/不良检测
├── data/                       # 数据
│   ├── dictionaries/           # 词库
│   └── crawler.db              # SQLite 数据库（自动生成）
├── scrapy.cfg                  # Scrapy 配置
├── run_crawl.py                # 爬虫启动器
├── init_db.py                  # 数据库初始化
├── run_pipeline.py             # 分词+分析全流程
├── requirements.txt            # 依赖清单
└── test_scrapy.py              # 一键测试脚本
```

## 🛡️ 反爬配置

所有反爬策略集中在 `news_spider/settings.py` 中：

| 策略 | 说明 |
|------|------|
| **AutoThrottle** | 自动调速：网站响应慢则降速，响应快则提速 |
| **并发控制** | 总并发 8，每域名最多 4 个并发请求 |
| **随机延迟** | 基础 0.8s，实际在 0.4~1.2s 间随机 |
| **UA 轮换** | 10 个不同浏览器 UA 自动切换 |
| **请求重试** | 超时/服务端错误自动重试 3 次 |
| **Cookie 保持** | 自动管理会话 Cookie |
| **代理池** | 已预留中间件接口，需要时开启 |

## 🔧 扩展爬虫

在 `news_spider/spiders/` 下新建文件，继承 `scrapy.Spider` 实现 `parse()` 和 `parse_detail()`：

```python
class MySpider(scrapy.Spider):
    name = "mysite"
    domain = "example.com"
    category = "分类"
    start_urls = ["https://example.com/"]

    def parse(self, response):
        # 提取文章链接 + 翻页
        ...

    def parse_detail(self, response):
        # 提取字段 → yield NewsItem
        ...
```

然后在 `news_spider/spiders/__init__.py` 的 `SPIDER_MAP` 和 `ACTIVE_SPIDERS` 中注册。

## 📊 Streamlit 页面说明

- **首页**: 数据概览、快速文本测试
- **EDA**: 数据采集统计、文本特征、高频词、词云
- **分词对比**: 三种算法并列展示、横向对比
- **情感分析**: 实时情感判定、批量情感分布
- **敏感检测**: 敏感/不良检测、词库管理

## 📝 注意事项

- pynlpir 首次运行需要联网下载数据包（约 30MB）
- 如需终止爬虫按 `Ctrl+C`，下次运行自动跳过已爬 URL（URL 去重）
- 支持断点续爬: `python run_crawl.py --name xinhua --jobdir data/jobs/xinhua`
- CSDN 和 博客园因 SSL 兼容性问题暂未启用，后续修复
