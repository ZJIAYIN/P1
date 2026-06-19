# P1 文本采集与分析平台

综合性文本采集、分词、分析与可视化平台。

## 📋 功能概览

| 模块 | 功能 |
|------|------|
| 🕷️ **爬虫** | Requests + BS4 采集 10+ 网站，目标 20 万+ 网页 |
| 🔤 **分词** | jieba / pynlpir(中科院NLPIR) / snownlp 三种分词算法对比 |
| 🔴 **敏感检测** | 分级敏感词库加权评分 |
| 😊 **情感分析** | 情感词典 + 否定词/程度副词规则 |
| ⚠️ **不良信息检测** | 关键词 + 统计特征综合评分 |
| 📊 **交互应用** | Streamlit 多页面可视化平台 |

## 🚀 快速开始

### 1. 环境配置

```bash
# 创建虚拟环境
python -m venv .venv

# Windows:
.venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 数据库初始化

```bash
python init_db.py
```

### 3. 运行爬虫

```bash
# 直接运行爬虫调度器
python run_pipeline.py --crawl --no-tokenize --no-analyze
```

或者单独运行新华社爬虫测试：
```bash
python -c "from crawler.spiders.xinhua import XinhuaSpider; from crawler.config import SPIDERS; XinhuaSpider(SPIDERS[0]).crawl(100)"
```

### 4. 分词与分析

```bash
# 对已爬取的数据进行分词和分析
python run_pipeline.py --no-crawl
```

### 5. 启动交互应用

```bash
streamlit run app/main.py
```

## 📁 项目结构

```
P1/
├── crawler/                  # 爬虫模块
│   ├── spiders/
│   │   └── xinhua.py        # 新华社爬虫
│   ├── base_spider.py        # 爬虫基类
│   ├── config.py             # 网站配置
│   ├── scheduler.py          # 调度器
│   └── storage.py            # 数据库操作
├── analysis/                 # 分析模块
│   ├── tokenizer/            # 分词
│   │   ├── jieba_tokenizer.py
│   │   ├── pynlpir_tokenizer.py
│   │   └── snownlp_tokenizer.py
│   ├── sensitive.py          # 敏感检测
│   ├── sentiment.py          # 情感分析
│   └── abuse_detector.py     # 不良信息检测
├── app/                      # Streamlit 应用
│   ├── main.py               # 首页
│   └── pages/
│       ├── 01_EDA.py         # EDA 可视化
│       ├── 02_tokenizer.py   # 分词对比
│       ├── 03_sentiment.py   # 情感分析
│       └── 04_detection.py   # 敏感/不良检测
├── data/                     # 数据
│   ├── dictionaries/         # 词库
│   └── crawler.db            # SQLite 数据库（自动生成）
├── init_db.py                # 数据库初始化
├── run_pipeline.py           # 全流程处理
└── requirements.txt          # 依赖清单
```

## 🔧 扩展爬虫

在 `crawler/spiders/` 下新建文件，继承 `BaseSpider` 实现 `parse_list()` 和 `parse_detail()` 即可。

然后在 `crawler/scheduler.py` 的 `get_spider_class()` 中添加映射，并在 `crawler/config.py` 的 `SPIDERS` 中添加配置。

## 📊 Streamlit 页面说明

- **首页**: 数据概览、快速文本测试
- **EDA**: 数据采集统计、文本特征、高频词、词云
- **分词对比**: 三种算法并列展示、横向对比
- **情感分析**: 实时情感判定、批量情感分布
- **敏感检测**: 敏感/不良检测、词库管理

## 📝 注意事项

- pynlpir 首次运行需要初始化数据包，会自动下载（约 30MB），请保持网络畅通
- 如需终止爬虫按 `Ctrl+C`，已爬取数据不会丢失
- 爬虫遵循网站的 robots.txt 规范，设置合理的请求间隔
