"""
分词算法对比页面
三种分词算法并列展示
"""

import streamlit as st
import sys
import os
import time
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from analysis.tokenizer import tokenize_all, get_tokenizer, TOKENIZERS
from crawler.storage import get_all_pages, count_pages


st.set_page_config(page_title="分词对比", page_icon="🔤", layout="wide")
st.title("🔤 三种分词算法对比")

st.markdown("""
| 算法 | 原理 | 特点 |
|------|------|------|
| **jieba** | 前缀词典 + DAG + HMM | 速度快，通用性强 |
| **pynlpir** | 条件随机场 (CRF) | 中科院 NLPIR，准确率高 |
| **snownlp** | 字符生成模型 | 轻量级，附带情感分析能力 |
""")


# ===== 输入模式选择 =====
st.markdown("---")
input_mode = st.radio("选择输入模式", ["📝 手动输入文本", "📄 从数据库选择文章"], horizontal=True)

text = ""
if input_mode == "📝 手动输入文本":
    text = st.text_area(
        "输入要分词的中文文本",
        value="新华社北京6月19日电 国务院总理李强6月19日主持召开国务院常务会议，研究促进新能源汽车产业高质量发展的政策措施。",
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
            st.caption(f"选取正文前 {len(text)} 字进行分词")
    else:
        st.warning("数据库暂无数据，请先使用手动输入模式")
        text = st.text_area("输入要分词的中文文本", height=120)

if not text or not text.strip():
    st.info("请输入文本后开始分词对比")
    st.stop()

# ===== 分词对比 =====
st.markdown("---")
st.header("📊 分词结果对比")

if st.button("🚀 开始分词对比", type="primary"):

    results = {}
    times = {}

    # 三种分词器分别处理
    tokenizer_names = list(TOKENIZERS.keys())
    tabs = st.tabs([f"📌 {name}" for name in tokenizer_names])

    for idx, name in enumerate(tokenizer_names):
        with tabs[idx]:
            st.subheader(f"{name} 分词结果")

            tokenizer = get_tokenizer(name)

            try:
                # 计时
                with st.spinner(f"正在使用 {name} 分词..."):
                    start = time.time()
                    tokens = tokenizer.tokenize(text)
                    elapsed = time.time() - start

                results[name] = tokens
                times[name] = elapsed

                # 展示分词结果
                st.success(f"⏱️ 耗时: {elapsed:.4f} 秒 | 词数: {len(tokens)}")

                # 分词序列展示
                st.markdown("**分词序列**:")
                st.markdown("`" + "  |  ".join(tokens[:80]) + "`")
                if len(tokens) > 80:
                    st.caption(f"... 仅展示前80个词，共 {len(tokens)} 个")

                # 词性标注（如果支持）
                if hasattr(tokenizer, "tokenize_with_pos"):
                    try:
                        with st.spinner("正在标注词性..."):
                            pos_result = tokenizer.tokenize_with_pos(text[:500])
                        st.markdown("**词性标注 (前30个)**:")
                        pos_df = pd.DataFrame(pos_result[:30], columns=["词语", "词性"])
                        st.dataframe(pos_df, width="stretch")
                    except Exception:
                        pass

            except Exception as e:
                st.error(f"{name} 分词失败: {e}")
                results[name] = []
                times[name] = 0

    # ===== 横向对比 =====
    st.markdown("---")
    st.header("⚖️ 横向对比")

    col1, col2, col3 = st.columns(3)

    valid_results = {k: v for k, v in results.items() if v}

    if valid_results:
        # 耗时对比
        st.subheader("⏱️ 耗时对比")
        time_df = pd.DataFrame(
            [{"分词器": name, "耗时(秒)": times[name]} for name in valid_results]
        )
        st.bar_chart(time_df.set_index("分词器"))

        # 词数对比
        st.subheader("📏 分词数量对比")
        count_df = pd.DataFrame(
            [{"分词器": name, "词数": len(tokens)} for name, tokens in valid_results.items()]
        )
        st.bar_chart(count_df.set_index("分词器"))

        # 差异词分析
        st.subheader("🔄 分词差异分析")
        all_sets = {}
        for name, tokens in valid_results.items():
            all_sets[name] = set(tokens)

        # 找出每个分词器独有的词
        names = list(all_sets.keys())
        unique_details = []
        for i, name in enumerate(names):
            others = set()
            for j, other_name in enumerate(names):
                if i != j:
                    others |= all_sets[other_name]
            unique = all_sets[name] - others
            if unique:
                unique_details.append({
                    "分词器": name,
                    "独有词数": len(unique),
                    "示例": "、".join(list(unique)[:10]),
                })

        if unique_details:
            st.table(pd.DataFrame(unique_details))
        else:
            st.info("所有分词器结果一致")
