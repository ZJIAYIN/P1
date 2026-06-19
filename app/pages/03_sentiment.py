"""
文本情感分析页面
"""

import streamlit as st
import sys
import os
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from analysis.sentiment import get_analyzer
from crawler.storage import get_connection, count_pages, get_all_pages


st.set_page_config(page_title="情感分析", page_icon="📈", layout="wide")
st.title("😊 文本情感属性判定")

st.markdown("""
**方法**: 情感词典 + 否定词/程度副词规则
- 使用内置情感词典（正面词 + 负面词）
- 否定词翻转极性（不、没、无……）
- 程度副词调整权重（非常、很、稍微……）
""")

# ===== 情感词典统计 =====
analyzer = get_analyzer()
dict_stats = analyzer.get_dictionary_stats()

col1, col2, col3, col4 = st.columns(4)
col1.metric("📚 词典总数", dict_stats["total"])
col2.metric("😊 正面词", dict_stats["positive"])
col3.metric("😠 负面词", dict_stats["negative"])
col4.metric("📊 程度副词", dict_stats["degree_words"])


# ===== 实时分析 =====
st.markdown("---")
st.header("📝 实时情感分析")

input_mode = st.radio("输入方式", ["手动输入", "从数据库选择"], horizontal=True)

text = ""
if input_mode == "手动输入":
    text = st.text_area(
        "输入要分析情感的中文文本",
        value="这部电影非常精彩，演员演技出色，剧情引人入胜，强烈推荐！",
        height=120,
    )
else:
    total = count_pages()
    if total > 0:
        pages = get_all_pages(limit=50)
        options = {f"[{p['id']}] {p['title'][:50]}": p for p in pages}
        selected = st.selectbox("选择一篇文章", list(options.keys()))
        if selected:
            text = options[selected].get("content", "")[:2000]
    else:
        st.warning("暂无数据")
        text = st.text_area("输入文本", height=120)

if text and text.strip():
    col1, col2 = st.columns([1, 1])

    with col1:
        if st.button("🔍 分析情感", type="primary"):
            with st.spinner("正在分析..."):
                result = analyzer.analyze(text)

            st.markdown("---")
            st.subheader("分析结果")

            emoji_map = {"positive": "😊 正向", "negative": "😠 负向", "neutral": "😐 中性"}
            score = result["score"]
            label = result["label"]

            # 情感仪表盘
            st.markdown(f"### {emoji_map.get(label, label)}")
            st.metric("情感得分", f"{score:.4f}", delta=f"{'正向' if score > 0 else '负向' if score < 0 else '中性'}")

            # 进度条展示强度
            abs_score = abs(score)
            st.progress(abs_score)
            st.caption(f"情感强度: {abs_score:.2%}")

            # 详细信息
            details = result.get("details", {})
            if details.get("matched_words"):
                st.subheader("📋 详细分析")
                st.markdown(f"- 匹配到情感词: **{details['word_count']}** 个")
                st.markdown(f"- 总得分: **{details['total_score']:.2f}**")

                # 展示匹配的词汇
                words_df = pd.DataFrame(details["matched_words"])
                st.dataframe(words_df, width="stretch")

    with col2:
        st.subheader("📖 输入文本预览")
        st.text_area("文本", text[:500], height=300, disabled=True, label_visibility="collapsed")

# ===== 批量统计 =====
st.markdown("---")
st.header("📊 批量情感统计")

if st.button("📊 统计数据库中的情感分布"):
    with st.spinner("正在统计..."):
        conn = get_connection()
        try:
            df = pd.read_sql_query(
                """SELECT p.id, p.title, p.domain, p.publish_time,
                          a.sentiment_label, a.sentiment_score
                   FROM pages p
                   LEFT JOIN analysis a ON p.id = a.page_id
                   WHERE a.sentiment_label IS NOT NULL
                   LIMIT 1000""",
                conn,
            )

            if not df.empty:
                col1, col2 = st.columns(2)

                with col1:
                    st.subheader("情感分布")
                    dist = df["sentiment_label"].value_counts()
                    st.bar_chart(dist)

                with col2:
                    st.subheader("各网站情感倾向")
                    try:
                        site_sent = df.groupby(["domain", "sentiment_label"]).size().unstack(fill_value=0)
                        st.dataframe(site_sent, width="stretch")
                    except Exception:
                        pass

                # 情感得分分布
                st.subheader("情感得分分布")
                st.bar_chart(pd.DataFrame({"score": df["sentiment_score"]}))

                # 极端情感文章
                st.subheader("🎯 情感最强烈的文章")
                extreme = df.nlargest(10, "sentiment_score")[["title", "sentiment_score", "sentiment_label"]]
                st.dataframe(extreme, width="stretch")

            else:
                st.info('数据库中暂无分析结果，请先在"敏感检测"页面运行批量分析')
        finally:
            conn.close()
