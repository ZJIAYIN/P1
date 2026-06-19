"""
基于 jieba 的分词器
- 精确模式分词
- 支持自定义词典
"""

import jieba
import time


class JiebaTokenizer:
    """jieba 分词封装"""

    def __init__(self, user_dict: str = None):
        self.name = "jieba"
        if user_dict:
            jieba.load_userdict(user_dict)

    def tokenize(self, text: str) -> list[str]:
        """分词主接口，返回分词结果列表"""
        if not text or not text.strip():
            return []
        return jieba.lcut(text.strip())

    def tokenize_with_time(self, text: str) -> tuple[list[str], float]:
        """分词并返回耗时（秒）"""
        start = time.time()
        tokens = self.tokenize(text)
        elapsed = time.time() - start
        return tokens, elapsed

    def tokenize_with_pos(self, text: str) -> list[tuple[str, str]]:
        """分词并返回词性标注"""
        import jieba.posseg as pseg
        words = pseg.lcut(text)
        return [(w.word, w.flag) for w in words]
