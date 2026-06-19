"""
分词器统一入口
三种分词算法：
  - jieba: 基于词典 + HMM
  - pynlpir: 中科院 NLPIR，基于 CRF
  - snownlp: 基于字符生成模型
"""

from .jieba_tokenizer import JiebaTokenizer
from .pynlpir_tokenizer import PynlpirTokenizer
from .snownlp_tokenizer import SnownlpTokenizer

TOKENIZERS = {
    "jieba": JiebaTokenizer,
    "pynlpir": PynlpirTokenizer,
    "snownlp": SnownlpTokenizer,
}


def get_tokenizer(name: str):
    """根据名称获取分词器实例"""
    if name not in TOKENIZERS:
        raise ValueError(f"未知分词器: {name}，可选: {list(TOKENIZERS.keys())}")
    return TOKENIZERS[name]()


def tokenize_all(text: str) -> dict[str, list[str]]:
    """用所有分词器进行分词，返回 {name: tokens}"""
    results = {}
    for name, cls in TOKENIZERS.items():
        tokenizer = cls()
        results[name] = tokenizer.tokenize(text)
    return results
