"""
文本情感属性判定模块

采用情感词典 + 否定词 + 程度副词规则判定文本情感倾向。
不依赖训练数据，使用词典匹配方式计算情感得分。

算法流程：
  1. 用 jieba 对文本分词
  2. 逐词判断是否在情感词典中（正向词 > 0，负向词 < 0）
  3. 检查前一个词是否为否定词（翻转极性）或程度副词（调整权重）
  4. 综合计算最终得分 (-1~1) 并映射到 positive / negative / neutral 标签
"""

import re
import os
import csv

DICT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "dictionaries")


class SentimentAnalyzer:
    """情感分析器。

    基于词典规则判断文本情感倾向，支持否定翻转和程度副词加权。
    情感词典持久化在 sentiment_dict.csv 文件中，首次运行自动生成默认词典。
    """

    def __init__(self):
        """初始化情感分析器，加载情感词典和规则词表。"""
        # 情感词典 {词: 分数}  正向 > 0, 负向 < 0
        self.sentiment_dict = {}
        # 否定词集合：修饰情感词时翻转其极性
        self.negation_words = {
            "不", "没", "无", "非", "莫", "勿", "别", "甭",
            "没有", "不是", "不会", "不能", "不要", "不太",
            "难以", "从未", "毫不", "从不", "并非", "绝非",
        }
        # 程度副词 {词: 系数}：修饰情感词时调整其强度
        self.degree_words = {
            "极其": 2.0, "极度": 2.0, "非常": 1.8, "十分": 1.8,
            "特别": 1.6, "相当": 1.5, "很": 1.4, "挺": 1.3,
            "比较": 1.2, "稍微": 0.7, "略微": 0.7, "有点": 0.6,
            "有些": 0.6, "几乎": 0.5, "丝毫": 0.3,
            "太": 1.5, "超": 1.6, "更": 1.3, "最": 1.7,
            "超级": 1.8, "格外": 1.5, "多么": 1.4,
        }
        self._load_sentiment_dict()

    def _load_sentiment_dict(self):
        """从 CSV 文件加载情感词典，不存在则生成默认词典。"""
        dict_path = os.path.join(DICT_DIR, "sentiment_dict.csv")
        if os.path.exists(dict_path):
            with open(dict_path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    if len(row) >= 2:
                        word, score = row[0], row[1]
                        try:
                            self.sentiment_dict[word.strip()] = float(score)
                        except ValueError:
                            pass
        else:
            self._init_default_dict()
            self._save_dict()

    def _init_default_dict(self):
        """创建默认情感词典。

        包含基础的正/负面情感词各约 50~60 个，覆盖日常表达中
        常用的情感词汇。正向词分数 > 0，负向词分数 < 0，
        分数绝对值表示情感强度（1.0~2.5）。
        """
        # 正面词（分数 1.0~2.5）
        positive = {
            "好": 1.5, "棒": 1.5, "优秀": 2.0, "完美": 2.5, "出色": 2.0,
            "精彩": 2.0, "喜欢": 1.5, "爱": 1.5, "美丽": 1.5, "漂亮": 1.5,
            "开心": 2.0, "高兴": 2.0, "幸福": 2.0, "快乐": 2.0, "感动": 1.5,
            "赞": 1.5, "厉害": 1.5, "强大": 1.5, "先进": 1.5, "成功": 1.5,
            "伟大": 2.0, "光荣": 1.5, "正确": 1.0, "进步": 1.5, "创新": 1.5,
            "发展": 1.0, "提高": 1.0, "改善": 1.0, "期待": 1.0, "希望": 1.0,
            "美好": 2.0, "善良": 1.5, "真诚": 1.5, "和谐": 1.5, "繁荣": 1.5,
            "便捷": 1.0, "高效": 1.0, "舒适": 1.5, "方便": 1.0, "丰富": 1.0,
            "值得": 1.0, "推荐": 1.0, "满意": 1.5, "惊叹": 2.0, "振奋": 2.0,
            "优势": 1.0, "机遇": 1.0, "贡献": 1.5, "突破": 1.5, "领先": 1.5,
            "好看": 1.5, "好用": 1.0, "好玩": 1.0, "好吃": 1.0, "好听": 1.0,
            "惊艳": 2.0, "震撼": 2.0, "感人": 1.5, "温馨": 1.5, "浪漫": 1.5,
        }
        # 负面词（分数 -1.0~-2.5）
        negative = {
            "差": -1.5, "烂": -2.0, "糟糕": -2.0, "垃圾": -2.5, "恶心": -2.0,
            "讨厌": -1.5, "恨": -2.0, "丑": -1.5, "失败": -2.0, "落后": -1.5,
            "痛苦": -2.0, "难过": -1.5, "伤心": -1.5, "失望": -1.5, "郁闷": -1.5,
            "愤怒": -2.0, "生气": -1.5, "恼火": -2.0, "焦虑": -1.5, "害怕": -1.5,
            "严重": -1.0, "危机": -1.5, "问题": -0.5, "困难": -1.0, "危险": -1.5,
            "腐败": -2.5, "贪污": -2.5, "欺诈": -2.5, "虚假": -2.0, "欺骗": -2.0,
            "恶劣": -2.0, "丑陋": -2.0, "可耻": -2.0, "卑鄙": -2.0, "无耻": -2.5,
            "悲剧": -2.0, "灾难": -2.5, "恐怖": -2.0, "惨": -2.0, "痛心": -2.0,
            "指责": -1.5, "批评": -1.0, "抱怨": -1.5, "咒骂": -2.0, "侮辱": -2.5,
            "诈骗": -2.5, "造假": -2.0, "违法": -2.5, "犯罪": -2.5, "暴力": -2.0,
            "污染": -1.5, "浪费": -1.5, "破坏": -2.0, "损害": -1.5, "伤害": -2.0,
            "无聊": -1.0, "乏味": -1.0, "枯燥": -1.0, "平庸": -0.5, "普通": 0,
            "难吃": -1.5, "难看": -1.5, "难用": -1.0, "难听": -1.5, "不值": -1.0,
        }
        self.sentiment_dict.update(positive)
        self.sentiment_dict.update(negative)

    def _save_dict(self):
        """将情感词典保存到 CSV 文件。"""
        dict_path = os.path.join(DICT_DIR, "sentiment_dict.csv")
        os.makedirs(os.path.dirname(dict_path), exist_ok=True)
        with open(dict_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for word, score in sorted(self.sentiment_dict.items()):
                writer.writerow([word, score])

    def analyze(self, text: str) -> dict:
        """分析文本的情感倾向。

        实现步骤：
        1. 使用 jieba 对文本分词
        2. 遍历每个词，判断是否在情感词典中
        3. 检查前一个词是否为否定词（翻转情感极性）
        4. 检查前一个词是否为程度副词（调整情感强度）
        5. 计算加权得分并归一化到 -1~1

        Args:
            text: 待分析的中文文本

        Returns:
            dict: 分析结果，包含：
                - score: 归一化情感得分 (-1~1)，正向为正，负向为负
                - label: 情感标签 ("positive" / "negative" / "neutral")
                - details: 详细分析过程，包含：
                    - total_score: 原始总分
                    - word_count: 匹配到的情感词数量
                    - matched_words: 每个匹配到的情感词详情
        """
        if not text or not text.strip():
            return {"score": 0, "label": "neutral", "details": {}}

        # 用 jieba 分词，在词级别上做情感判断
        import jieba
        words = jieba.lcut(text.strip())

        total_score = 0
        word_count = 0
        matched_words = []

        # 逐词扫描，检查当前词是否被前一词（否定/程度）修饰
        i = 0
        while i < len(words):
            word = words[i]
            degree_mult = 1.0
            negated = False

            # ---- 否定检测：前一个词是否是否定词 ----
            if i >= 1:
                prev = words[i - 1]
                if prev in self.negation_words:
                    negated = True

            # ---- 双字否定检测：前两字组合是否构成否定 ----
            if i >= 1:
                prev = words[i - 1]
                # 例如 "太差" → "不" + "太差" = "不太差"，双否定
                if prev + word in self.negation_words:
                    i += 1
                    continue
            if i >= 2:
                prev2 = words[i - 2] + words[i - 1]
                if prev2 in self.negation_words:
                    negated = True

            # ---- 情感词匹配 ----
            if word in self.sentiment_dict:
                base_score = self.sentiment_dict[word]

                # ---- 程度副词检测：前一词是否是程度副词 ----
                if i >= 1:
                    prev = words[i - 1]
                    if prev in self.degree_words:
                        degree_mult = self.degree_words[prev]
                if i >= 2:
                    prev2 = words[i - 2]
                    if prev2 in self.degree_words:
                        # 如果程度副词前还有否定，如 "不是很好"
                        if i >= 3 and words[i - 3] in self.negation_words:
                            negated = True
                        degree_mult = max(degree_mult, self.degree_words[prev2])

                # 计算最终得分：基础分 × 程度系数（并处理否定翻转）
                final_score = base_score * degree_mult
                if negated:
                    final_score = -final_score

                total_score += final_score
                word_count += 1
                matched_words.append({
                    "word": word,
                    "base_score": base_score,
                    "negated": negated,
                    "degree": degree_mult,
                    "final_score": round(final_score, 4),
                })

            i += 1

        # 归一化到 -1~1：平均分 / 2.0 再截断到 [-1, 1]
        if word_count > 0:
            avg_score = total_score / word_count
            normalized = max(-1.0, min(1.0, avg_score / 2.0))
        else:
            normalized = 0.0

        # 标签判定（阈值 0.1 用于过滤微弱情感）
        if normalized >= 0.1:
            label = "positive"
        elif normalized <= -0.1:
            label = "negative"
        else:
            label = "neutral"

        return {
            "score": round(normalized, 4),
            "label": label,
            "details": {
                "total_score": total_score,
                "word_count": word_count,
                "matched_words": matched_words,
            },
        }

    def batch_analyze(self, texts: list[str]) -> list[dict]:
        """批量分析多个文本的情感倾向。

        Args:
            texts: 待分析的文本列表

        Returns:
            list[dict]: 每个文本的分析结果
        """
        return [self.analyze(t) for t in texts]

    def get_dictionary_stats(self) -> dict:
        """获取情感词典的统计信息。

        Returns:
            dict: 词典统计，包含总词数、正/负面词数、程度副词数、否定词数
        """
        pos = sum(1 for s in self.sentiment_dict.values() if s > 0)
        neg = sum(1 for s in self.sentiment_dict.values() if s < 0)
        return {
            "total": len(self.sentiment_dict),
            "positive": pos,
            "negative": neg,
            "degree_words": len(self.degree_words),
            "negation_words": len(self.negation_words),
        }


# 全局单例
_default_analyzer = None


def get_analyzer() -> SentimentAnalyzer:
    """获取全局唯一的情感分析器实例。

    懒加载模式，首次调用时创建并缓存。

    Returns:
        SentimentAnalyzer: 全局情感分析器
    """
    global _default_analyzer
    if _default_analyzer is None:
        _default_analyzer = SentimentAnalyzer()
    return _default_analyzer
