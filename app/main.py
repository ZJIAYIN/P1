"""
Streamlit 交互应用主入口
"""

import streamlit as st
import sys
import os

# 将项目根目录加入 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from crawler.storage import get_stats, count_pages, count_by_domain
from analysis.tokenizer import TOKENIZERS

st.set_page_config(
    page_title="文本采集与分析平台",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 侧边栏导航
st.sidebar.title("📊 文本分析平台")
st.sidebar.markdown("---")
st.sidebar.markdown("### 导航")

# 侧边栏统计信息
st.sidebar.markdown("---")
st.sidebar.markdown("### 📈 数据概览")
try:
    stats = get_stats()
    st.sidebar.metric("📄 已采集文章", stats["total_pages"])
    st.sidebar.metric("🔤 已分词", stats["tokenized_pages"])
    st.sidebar.metric("📊 已分析", stats["analyzed_pages"])
except Exception:
    st.sidebar.metric("📄 已采集文章", 0)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔧 分词器状态")
for name in TOKENIZERS:
    st.sidebar.success(f"✅ {name}")

st.sidebar.markdown("---")
st.sidebar.caption("P1 文本采集与分析平台 v1.0")


# 首页内容
st.title("🏠 文本采集与分析平台")

st.markdown("""
### 平台功能概览

本平台实现了从 **网页采集** → **分词处理** → **文本分析** → **可视化展示** 的完整流程。

#### 📋 功能模块
| 页面 | 功能 |
|------|------|
| 📊 **EDA分析** | 数据采集统计、文本特征分布、高频词分析、词云展示 |
| 🔤 **分词对比** | 三种分词算法（jieba / THULAC / LTP）并列对比展示 |
| 😊 **情感分析** | 文本情感属性判定，情感分布统计 |
| 🚨 **敏感检测** | 文本敏感性判定、不良信息快速检测、词库管理 |

#### 🔤 分词算法
- **jieba** — 基于前缀词典和 HMM 模型，速度快，通用性强
- **pynlpir** — 中科院 NLPIR，基于条件随机场 (CRF)，准确率高
- **snownlp** — 基于字符生成模型，轻量级，附带情感分析能力

#### 🛡️ 文本分析能力
- **敏感性判定** — 分级敏感词库加权评分（高危/中危/低危）
- **情感分析** — 情感词典 + 否定词/程度副词规则
- **不良信息检测** — 关键词 + 统计特征综合评分
""")

# 数据概览仪表盘
st.markdown("---")
st.header("📊 实时数据仪表盘")

try:
    stats = get_stats()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📄 总文章数", stats["total_pages"])
    col2.metric("🔤 已分词", stats["tokenized_pages"])
    col3.metric("📊 已分析", stats["analyzed_pages"])
    col4.metric("🌐 来源网站", len(stats["domain_distribution"]))

    # 来源分布
    if stats["domain_distribution"]:
        st.subheader("🌐 数据来源分布")
        import pandas as pd
        df = pd.DataFrame(stats["domain_distribution"])
        st.bar_chart(df.set_index("domain"))

    # 情感分布
    if stats.get("sentiment_distribution"):
        st.subheader("😊 情感分布")
        col1, col2 = st.columns(2)
        with col1:
            sd = stats["sentiment_distribution"]
            total = sum(sd.values())
            for label, cnt in sd.items():
                emoji = {"positive": "😊", "negative": "😠", "neutral": "😐"}
                pct = cnt / total * 100
                st.metric(f"{emoji.get(label, '')} {label}", cnt, f"{pct:.1f}%")

except Exception as e:
    st.info("💡 暂无数据。请先运行爬虫采集数据。")

# 快速测试区
st.markdown("---")
st.header("🔬 快速测试")
test_text = st.text_area(
    "输入文本进行快速分析",
    value="",
    placeholder="在这里输入一段中文文本...",
    height=100,
)
if test_text:
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔤 分词结果")
        from analysis.tokenizer import tokenize_all
        results = tokenize_all(test_text)
        for name, tokens in results.items():
            st.markdown(f"**{name}**: {' | '.join(tokens[:30])}")
            st.caption(f"词数: {len(tokens)}")

    with col2:
        st.subheader("🛡️ 分析结果")
        from analysis.sensitive import get_detector as get_sensitive
        from analysis.sentiment import get_analyzer
        from analysis.abuse_detector import get_detector as get_abuse

        sensitive = get_sensitive().detect(test_text)
        sentiment = get_analyzer().analyze(test_text)
        abuse = get_abuse().detect(test_text)

        emoji_map = {"positive": "😊", "negative": "😠", "neutral": "😐"}
        st.markdown(f"**敏感性**: {sensitive['label']} (得分: {sensitive['score']:.3f})")
        st.markdown(f"**情感**: {emoji_map.get(sentiment['label'], '')} {sentiment['label']} (得分: {sentiment['score']:.3f})")
        st.markdown(f"**不良信息**: {abuse['label']} (得分: {abuse['score']:.3f})")
        st.caption(f"理由: {abuse['reason']}")
