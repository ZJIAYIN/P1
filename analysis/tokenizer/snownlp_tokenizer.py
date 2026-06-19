"""
基于 SnowNLP 的分词器
- 字符生成模型分词
- 同时支持情感分析、关键词提取等
"""

import time


class SnownlpTokenizer:
    """SnowNLP 分词封装"""

    def __init__(self):
        self.name = "snownlp"

    def tokenize(self, text: str) -> list[str]:
        """分词主接口，返回分词结果列表"""
        if not text or not text.strip():
            return []
        from snownlp import SnowNLP
        s = SnowNLP(text.strip())
        return s.words

    def tokenize_with_time(self, text: str) -> tuple[list[str], float]:
        """分词并返回耗时（秒）"""
        start = time.time()
        tokens = self.tokenize(text)
        elapsed = time.time() - start
        return tokens, elapsed

    def tokenize_with_pos(self, text: str) -> list[tuple[str, str]]:
        """SnowNLP 不直接支持词性标注，使用 jieba 的 posseg 作为替代"""
        import jieba.posseg as pseg
        words = pseg.lcut(text)
        return [(w.word, w.flag) for w in words]

    def analyze_sentiment(self, text: str) -> float:
        """情感分析（SnowNLP 自带）"""
        if not text or not text.strip():
            return 0.5
        from snownlp import SnowNLP
        s = SnowNLP(text.strip())
        return s.sentiments

    def get_summary(self, text: str, limit: int = 3) -> list[str]:
        """提取摘要"""
        if not text or not text.strip():
            return []
        from snownlp import SnowNLP
        s = SnowNLP(text.strip())
        return s.summary(limit)

    def get_keywords(self, text: str, limit: int = 5) -> list[str]:
        """提取关键词"""
        if not text or not text.strip():
            return []
        from snownlp import SnowNLP
        s = SnowNLP(text.strip())
        return s.keywords(limit)
