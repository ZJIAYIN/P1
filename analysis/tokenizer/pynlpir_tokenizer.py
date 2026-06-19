"""
基于 pynlpir (中科院 NLPIR) 的分词器
- 条件随机场 (CRF) 分词算法
- 支持词性标注
"""

import time


class PynlpirTokenizer:
    """pynlpir 分词封装"""

    def __init__(self):
        self.name = "pynlpir"
        self._initialized = False

    def _ensure_init(self):
        if not self._initialized:
            import pynlpir
            pynlpir.open()
            self._initialized = True
            self._pynlpir = pynlpir

    def tokenize(self, text: str) -> list[str]:
        """分词主接口，返回分词结果列表"""
        if not text or not text.strip():
            return []
        self._ensure_init()
        result = self._pynlpir.segment(text.strip(), pos_tagging=False)
        return list(result)

    def tokenize_with_time(self, text: str) -> tuple[list[str], float]:
        """分词并返回耗时（秒）"""
        start = time.time()
        tokens = self.tokenize(text)
        elapsed = time.time() - start
        return tokens, elapsed

    def tokenize_with_pos(self, text: str) -> list[tuple[str, str]]:
        """分词并返回词性标注"""
        if not text or not text.strip():
            return []
        self._ensure_init()
        result = self._pynlpir.segment(text.strip(), pos_tagging=True)
        return [(word, pos) for word, pos in result]

    def get_keywords(self, text: str, max_words: int = 20) -> list[tuple[str, float]]:
        """提取关键词"""
        if not text or not text.strip():
            return []
        self._ensure_init()
        return self._pynlpir.get_key_words(text.strip(), max_words)
