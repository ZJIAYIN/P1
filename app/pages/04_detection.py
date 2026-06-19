"""
文本敏感检测与不良信息检测页面
"""

import streamlit as st
import sys
import os
import sqlite3
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from analysis.sensitive import get_detector as get_sensitive_detector
from analysis.sentiment import get_analyzer
from analysis.abuse_detector import get_detector as get_abuse_detector
from crawler.storage import get_connection, count_pages


st.set_page_config(page_title="敏感检测", page_icon="🚨", layout="wide")
st.title("🚨 文本敏感性与不良信息检测")

st.markdown("""
### 检测能力
| 检测类型 | 方法 | 输出 |
|---------|------|------|
| 🔴 **敏感性判定** | 分级敏感词库加权评分 | 等级 normal/low/medium/high |
| 😊 **情感属性判定** | 情感词典 + 否定词/程度副词 | 得分 -1~1，标签 positive/negative/neutral |
| ⚠️ **不良信息检测** | 关键词快筛 + 统计特征综合评分 | 标签 normal/ad/spam/malicious |
""")

# ===== 实时检测 =====
st.markdown("---")
st.header("🔍 实时检测")

tab1, tab2 = st.tabs(["📝 文本检测", "📄 选择文章检测"])

sensitive_detector = get_sensitive_detector()
abuse_detector = get_abuse_detector()

with tab1:
    text = st.text_area(
        "输入要检测的文本",
        value="",
        height=150,
        placeholder="在此输入中文文本，系统将自动进行敏感检测、情感分析和不良信息判定...",
    )

    if text and text.strip():
        if st.button("🔍 开始检测", type="primary", key="detect_btn"):
            with st.spinner("正在分析..."):
                s_result = sensitive_detector.detect(text)
                a_result = abuse_detector.detect(text)

            # 结果展示
            col1, col2, col3 = st.columns(3)

            with col1:
                st.subheader("🔴 敏感性")
                label_map = {
                    "normal": ("✅ 正常", "green"),
                    "low": ("🟡 低度敏感", "orange"),
                    "medium": ("🟠 中度敏感", "orange"),
                    "high": ("🔴 高度敏感", "red"),
                }
                label_text, label_color = label_map.get(s_result["label"], ("未知", "gray"))
                st.markdown(f"### <span style='color:{label_color}'>{label_text}</span>",
                            unsafe_allow_html=True)
                st.metric("敏感得分", f"{s_result['score']:.4f}")
                if s_result["matches"]:
                    st.markdown("**匹配的敏感词**:")
                    for word, level, weight, count in s_result["matches"]:
                        level_name = {1: "高危", 2: "中危", 3: "低危"}
                        st.markdown(f"- `{word}` [{level_name.get(level, '未知')}] × {count} (权重 {weight})")

            with col2:
                st.subheader("😊 情感")
                from analysis.sentiment import get_analyzer
                sentiment = get_analyzer().analyze(text)
                emoji_map = {
                    "positive": ("😊 正向", "green"),
                    "negative": ("😠 负向", "red"),
                    "neutral": ("😐 中性", "gray"),
                }
                s_emoji, s_color = emoji_map.get(sentiment["label"], ("未知", "gray"))
                st.markdown(f"### <span style='color:{s_color}'>{s_emoji}</span>",
                            unsafe_allow_html=True)
                st.metric("情感得分", f"{sentiment['score']:.4f}")
                details = sentiment.get("details", {})
                if details.get("word_count", 0) > 0:
                    st.markdown(f"- 匹配情感词: {details['word_count']} 个")
                    st.markdown(f"- 总原始分: {details['total_score']:.2f}")

            with col3:
                st.subheader("⚠️ 不良信息")
                label_map2 = {
                    "normal": ("✅ 正常", "green"),
                    "ad": ("📢 广告", "orange"),
                    "spam": ("🗑️ 垃圾信息", "red"),
                    "malicious": ("🔪 恶意内容", "red"),
                }
                a_label, a_color = label_map2.get(a_result["label"], ("未知", "gray"))
                st.markdown(f"### <span style='color:{a_color}'>{a_label}</span>",
                            unsafe_allow_html=True)
                st.metric("不良得分", f"{a_result['score']:.4f}")
                if a_result["reason"]:
                    st.markdown(f"**判定理由**: {a_result['reason']}")

                # 特征详情
                features = a_result.get("features", {})
                if features:
                    with st.expander("📊 详细特征"):
                        st.json(features)

            # 敏感内容高亮
            if s_result["matches"]:
                st.markdown("---")
                st.subheader("📌 敏感词标注")
                highlighted = sensitive_detector.highlight_sensitive(text[:1000])
                st.markdown(highlighted)

with tab2:
    total = count_pages()
    if total > 0:
        pages = []
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT id, title, domain, substr(content, 1, 200) as preview "
                "FROM pages ORDER BY crawl_time DESC LIMIT 50"
            ).fetchall()
            pages = [dict(r) for r in rows]
        finally:
            conn.close()

        options = {f"[{p['id']}] {(p.get('title') or '无标题')[:50]}" for p in pages}
        # 改用 selectbox 但用列表
        options_list = sorted(options)
        selected = st.selectbox("选择文章", options_list)

        if selected:
            page_id = int(selected.split("]")[0].strip("["))
            conn = get_connection()
            try:
                row = conn.execute("SELECT * FROM pages WHERE id = ?", (page_id,)).fetchone()
                if row:
                    cols = [d[0] for d in conn.execute("PRAGMA table_info(pages)").fetchall()]
                    page_data = dict(zip(cols, row))
                    text = page_data.get("content", "")[:2000]

                    st.markdown(f"**标题**: {page_data.get('title', '')}")
                    st.markdown(f"**来源**: {page_data.get('domain', '')}")
                    st.markdown(f"**发布时间**: {page_data.get('publish_time', '')}")

                    if st.button("🔍 检测此文章", type="primary", key="page_detect"):
                        with st.spinner("正在分析..."):
                            s_result = sensitive_detector.detect(text)
                            a_result = abuse_detector.detect(text)

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("敏感得分", f"{s_result['score']:.4f}", s_result['label'])
                        with col2:
                            sentiment = get_analyzer().analyze(text)  # noqa: F811
                            st.metric("情感得分", f"{sentiment['score']:.4f}", sentiment['label'])
                        with col3:
                            st.metric("不良得分", f"{a_result['score']:.4f}", a_result['label'])

                        with st.expander("📄 文本预览"):
                            st.text(text[:500])
            finally:
                conn.close()
    else:
        st.warning("暂无数据")


# ===== 批量分析 =====
st.markdown("---")
st.header("📊 批量分析")

if st.button("▶️ 运行批量分析（对未分析的文章）"):
    with st.spinner("正在批量分析..."):
        conn = get_connection()
        try:
            # 获取未分析的文章
            rows = conn.execute(
                """SELECT p.id, p.content FROM pages p
                   LEFT JOIN analysis a ON p.id = a.page_id
                   WHERE a.id IS NULL AND length(p.content) > 20
                   LIMIT 500"""
            ).fetchall()

            if not rows:
                st.info("所有文章已完成分析")
            else:
                from analysis.sentiment import get_analyzer as get_sentiment
                sentiment = get_sentiment()
                progress_bar = st.progress(0)

                for i, (page_id, content) in enumerate(rows):
                    s_result = sensitive_detector.detect(content)
                    se_result = sentiment.analyze(content)
                    a_result = abuse_detector.detect(content)

                    # 保存到数据库
                    from crawler.storage import save_analysis
                    save_analysis(
                        page_id,
                        sensitivity={"score": s_result["score"], "label": s_result["label"],
                                     "words": [w[0] for w in s_result["matches"]]},
                        sentiment={"score": se_result["score"], "label": se_result["label"]},
                        abuse={"label": a_result["label"], "score": a_result["score"],
                               "reason": a_result["reason"]},
                    )

                    progress_bar.progress((i + 1) / len(rows))

                st.success(f"✅ 批量分析完成! 共分析 {len(rows)} 篇文章")
        finally:
            conn.close()


# ===== 词库管理 =====
st.markdown("---")
st.header("📚 敏感词库管理")

tab_l1, tab_l2, tab_l3 = st.tabs(["🔴 高危词库 (L1)", "🟠 中危词库 (L2)", "🟡 低危词库 (L3)"])

for tab, level, label in [
    (tab_l1, 1, "l1"),
    (tab_l2, 2, "l2"),
    (tab_l3, 3, "l3"),
]:
    with tab:
        words_info = sensitive_detector.get_all_words()[label]
        words = words_info["words"]
        weight = words_info["weight"]

        st.markdown(f"**权重**: {weight} 分/次 | **词数**: {len(words)}")

        # 展示词表
        if words:
            st.markdown("**当前词表**:")
            cols = st.columns(5)
            for i, word in enumerate(words):
                cols[i % 5].markdown(f"- `{word}`")

        # 添加新词
        st.markdown("---")
        new_word = st.text_input(f"添加{label}敏感词", key=f"add_{label}")
        if new_word:
            sensitive_detector.add_word(new_word.strip(), level)
            st.success(f"已添加: {new_word}")
            st.rerun()

        # 删除词
        if words:
            word_to_del = st.selectbox(f"选择要删除的词", [""] + words, key=f"del_{label}")
            if word_to_del:
                sensitive_detector.remove_word(word_to_del, level)
                st.success(f"已删除: {word_to_del}")
                st.rerun()

        # 重置为默认
        if st.button(f"重置{label}词库为默认", key=f"reset_{label}"):
            sensitive_detector._init_default_dicts()
            st.success("已重置")
            st.rerun()
