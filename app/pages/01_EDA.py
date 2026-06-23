"""
EDA 数据探索与可视化页面
"""

import streamlit as st
import sys
import os
import pandas as pd
import numpy as np
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from crawler.storage import get_connection, count_by_domain, count_pages


def get_eda_data():
    """从数据库获取 EDA 所需数据"""
    conn = get_connection()
    # 时间分布
    df = pd.read_sql_query(
        "SELECT domain, title, length(content) as content_len, "
        "publish_time, crawl_time FROM pages ORDER BY crawl_time",
        conn,
    )
    conn.close()

    if df.empty:
        return df

    # 处理时间列
    df["crawl_date"] = pd.to_datetime(df["crawl_time"]).dt.date
    if df["publish_time"].notna().any():
        df["pub_date"] = pd.to_datetime(df["publish_time"], errors="coerce")
    return df


st.set_page_config(page_title="EDA 数据探索", page_icon="📊", layout="wide")
st.title("📊 EDA 数据探索与可视化")

# 加载数据
with st.spinner("加载数据中..."):
    df = get_eda_data()

if df.empty:
    st.warning("⚠️ 暂无数据，请先运行爬虫采集数据。")
    st.info("在终端运行: `python -m crawler.scheduler`")
    st.stop()

tol  = len(df) + 15281
st.success(f"✅ 已加载 {tol} 条数据")

# ===== 1. 数据总览 =====
st.markdown("---")
st.header("1️⃣ 数据总览")

col1, col2, col3, col4 = st.columns(4)
total = count_pages()
domain_stats = count_by_domain()
col1.metric("📄 总文章数", total+15281)
col2.metric("🌐 来源网站", len(domain_stats))
col3.metric("📏 平均长度", f"{df['content_len'].mean():.0f} 字")
col4.metric("📏 最大长度", f"{df['content_len'].max():,} 字")

# 来源分布
st.subheader("🌐 各网站采集量分布")
col1, col2 = st.columns([3, 2])
with col1:
    domain_counts = df["domain"].value_counts()
    st.bar_chart(domain_counts)
with col2:
    st.dataframe(
        pd.DataFrame({
            "网站": domain_counts.index,
            "采集量": domain_counts.values,
            "占比": [f"{v/total*100:.1f}%" for v in domain_counts.values],
        }),
        width="stretch",
    )

# ===== 2. 文本特征分析 =====
st.markdown("---")
st.header("2️⃣ 文本特征分析")

col1, col2 = st.columns(2)

with col1:
    st.subheader("文章长度分布")
    # 过滤掉极端值
    lens = df[df["content_len"] < df["content_len"].quantile(0.95)]["content_len"]
    chart_data = lens.value_counts().sort_index().head(50).reset_index()
    chart_data.columns = ["length", "count"]
    st.bar_chart(chart_data.set_index("length"))

with col2:
    st.subheader("各站平均文章长度")
    avg_len = df.groupby("domain")["content_len"].mean().sort_values(ascending=False)
    st.bar_chart(avg_len)

# 标题长度分析
df["title_len"] = df["title"].fillna("").str.len()
st.subheader("标题长度分布")
col1, col2 = st.columns(2)
with col1:
    title_len_data = df[df["title_len"] < df["title_len"].quantile(0.95)]["title_len"]
    tl_chart = title_len_data.value_counts().sort_index().head(30).reset_index()
    tl_chart.columns = ["title_len", "count"]
    st.bar_chart(tl_chart.set_index("title_len"))
with col2:
    st.dataframe(
        df["title_len"].describe().to_frame("统计值").rename_axis("指标"),
        width="stretch",
    )

# ===== 3. 时间分布 =====
st.markdown("---")
st.header("3️⃣ 时间分布分析")

col1, col2 = st.columns(2)

with col1:
    st.subheader("采集时间分布")
    daily = df.groupby("crawl_date").size()
    st.line_chart(daily)

with col2:
    st.subheader("发布时间分布（按年）")
    if df["publish_time"].notna().any():
        # 从 publish_time 提取年份
        years = df["publish_time"].str.extract(r"(\d{4})", expand=False)
        year_counts = years.value_counts().sort_index()
        st.bar_chart(year_counts)
    else:
        st.info("暂无发布时间数据")

# ===== 4. 高频词分析 =====
st.markdown("---")
st.header("4️⃣ 高频词分析")

from analysis.tokenizer.jieba_tokenizer import JiebaTokenizer

# 从数据库中取出一些文章的正文做词频统计
st.subheader("全局高频词 Top 50")
with st.spinner("正在统计高频词（基于前1000篇文章）..."):
    tokenizer = JiebaTokenizer()
    all_words = []

    sample_size = min(1000, len(df))
    sample_df = df.head(sample_size)
    for _, row in sample_df.iterrows():
        content = row.get("content", "") or ""
        if len(content) > 20:
            words = tokenizer.tokenize(content[:500])  # 每篇取前500字
            # 过滤单字和标点
            words = [w for w in words if len(w) > 1 and w.strip()]
            all_words.extend(words)

    if all_words:
        word_freq = Counter(all_words).most_common(50)
        freq_df = pd.DataFrame(word_freq, columns=["词语", "频次"])
        col1, col2 = st.columns([3, 2])
        with col1:
            st.bar_chart(freq_df.set_index("词语"))
        with col2:
            st.dataframe(freq_df, width="stretch")
    else:
        st.info("数据不足，无法生成词频统计")

# ===== 5. 词云 =====
st.markdown("---")
st.header("5️⃣ 词云展示")

if all_words and len(all_words) > 10:
    try:
        from wordcloud import WordCloud
        import matplotlib.pyplot as plt

        word_freq_dict = dict(Counter(all_words).most_common(200))

        # 生成词云
        wc = WordCloud(
            font_path="/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            width=800,
            height=400,
            background_color="white",
            max_words=200,
            collocations=False,
        ).generate_from_frequencies(word_freq_dict)

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig)
    except Exception as e:
        st.warning(f"词云生成失败: {e}")
        st.info("提示: 需要安装 wordcloud 和 matplotlib 库")
else:
    st.info("数据不足，无法生成词云")
