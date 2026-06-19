"""
文本情感属性判定模块
采用情感词典 + 否定词 + 程度副词规则
"""

import re
import os
import csv

DICT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "dictionaries")


class SentimentAnalyzer:
    """情感分析器"""

    def __init__(self):
        # 情感词典 {词: 分数}  正向 > 0, 负向 < 0
        self.sentiment_dict = {}
        # 否定词
        self.negation_words = {
            "不", "没", "无", "非", "莫", "勿", "别", "甭",
            "没有", "不是", "不会", "不能", "不要", "不太",
            "难以", "从未", "毫不", "从不", "并非", "绝非",
        }
        # 程度副词 {词: 系数}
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
        """加载情感词典"""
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
        """初始化默认情感词典"""
        # 正面词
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
        # 负面词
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
        """保存情感词典到文件"""
        dict_path = os.path.join(DICT_DIR, "sentiment_dict.csv")
        os.makedirs(os.path.dirname(dict_path), exist_ok=True)
        with open(dict_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for word, score in sorted(self.sentiment_dict.items()):
                writer.writerow([word, score])

    def analyze(self, text: str) -> dict:
        """
        情感分析主接口
        返回: {
            "score": -1~1 (负向→正向),
            "label": "positive" | "negative" | "neutral",
            "details": { 详细分析过程 }
        }
        """
        if not text or not text.strip():
            return {"score": 0, "label": "neutral", "details": {}}

        total_score = 0
        word_count = 0
        matched_words = []
        negation_distance = 0  # 当前是否处于否定范围
        degree_multiplier = 1.0

        # 使用简单分词（空格/标点分隔）进行情感词定位
        # 对中文，按字符切分后滑动窗口匹配
        chars = text.strip()

        i = 0
        while i < len(chars):
            # 检测程度副词（优先匹配长词）
            degree_found = False
            for word in sorted(self.degree_words.keys(), key=len, reverse=True):
                if chars[i:i + len(word)] == word:
                    degree_multiplier = self.degree_words[word]
                    degree_found = True
                    # 跳过已匹配的词
                    # 但不移动 i，因为程度副词修饰后面的情感词
                    break

            # 检测否定词
            neg_found = False
            for word in sorted(self.negation_words, key=len, reverse=True):
                if chars[i:i + len(word)] == word:
                    negation_distance = len(word) + 5  # 接下来5个字符内翻转
                    neg_found = True
                    i += len(word)
                    break

            if degree_found or neg_found:
                i += 1
                continue

            # 检测情感词
            sent_found = False
            for word in sorted(self.sentiment_dict.keys(), key=len, reverse=True):
                if chars[i:i + len(word)] == word:
                    score = self.sentiment_dict[word]

                    # 应用否定翻转
                    if negation_distance > 0:
                        score = -score
                        negation_distance -= 1

                    # 应用程度副词
                    score *= degree_multiplier

                    total_score += score
                    word_count += 1
                    matched_words.append({
                        "word": word,
                        "base_score": self.sentiment_dict[word],
                        "negated": negation_distance > 0,
                        "degree": degree_multiplier,
                        "final_score": round(score, 4),
                    })

                    i += len(word)
                    sent_found = True
                    # 重置程度副词（只修饰最近的一个情感词）
                    degree_multiplier = 1.0
                    break

            if not sent_found:
                # 没有匹配到任何词，继续下一个字符
                if negation_distance > 0:
                    negation_distance -= 1
                i += 1

        # 计算平均得分
        if word_count > 0:
            avg_score = total_score / word_count
            # 归一化到 -1~1
            normalized = max(-1.0, min(1.0, avg_score / 2.0))
        else:
            normalized = 0.0

        # 标签判定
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
        """批量情感分析"""
        return [self.analyze(t) for t in texts]

    def get_dictionary_stats(self) -> dict:
        """获取词典统计信息"""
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
    """获取全局情感分析器"""
    global _default_analyzer
    if _default_analyzer is None:
        _default_analyzer = SentimentAnalyzer()
    return _default_analyzer
