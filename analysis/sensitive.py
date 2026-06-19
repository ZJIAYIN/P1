"""
文本敏感性判定模块
采用分级敏感词库 + 加权评分机制
"""

import re
import os
import json

# 敏感词文件路径
DICT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "dictionaries")
L1_FILE = os.path.join(DICT_DIR, "sensitive_l1.txt")
L2_FILE = os.path.join(DICT_DIR, "sensitive_l2.txt")
L3_FILE = os.path.join(DICT_DIR, "sensitive_l3.txt")


class SensitiveDetector:
    """敏感内容检测器"""

    def __init__(self):
        self.l1_words = []   # 高危，权重 10
        self.l2_words = []   # 中危，权重 5
        self.l3_words = []   # 低危，权重 2
        self._load_dictionaries()

    def _load_dictionaries(self):
        """加载各级敏感词库"""
        os.makedirs(DICT_DIR, exist_ok=True)

        self.l1_words = self._load_word_file(L1_FILE)
        self.l2_words = self._load_word_file(L2_FILE)
        self.l3_words = self._load_word_file(L3_FILE)

        # 如果词库为空，写入默认词示例
        if not self.l1_words and not self.l2_words and not self.l3_words:
            self._init_default_dicts()

    def _init_default_dicts(self):
        """初始化默认敏感词库（示例词）"""
        # L1 高危词示例
        default_l1 = []
        self._write_word_file(L1_FILE, default_l1)

        # L2 中危词示例
        default_l2 = [
            "暴力", "血腥", "恐怖袭击", "自杀", "毒品", "赌博",
        ]
        self._write_word_file(L2_FILE, default_l2)

        # L3 低危词示例
        default_l3 = [
            "广告", "推广", "代购", "兼职", "招商", "加盟",
            "代理", "微商", "直销", "返利",
        ]
        self._write_word_file(L3_FILE, default_l3)

        self.l1_words = default_l1
        self.l2_words = default_l2
        self.l3_words = default_l3

    @staticmethod
    def _load_word_file(filepath: str) -> list[str]:
        """从文件加载词库"""
        if not os.path.exists(filepath):
            return []
        words = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    words.append(line)
        return words

    @staticmethod
    def _write_word_file(filepath: str, words: list[str]):
        """写入词库文件"""
        with open(filepath, "w", encoding="utf-8") as f:
            for w in words:
                f.write(w + "\n")

    def add_word(self, word: str, level: int = 3):
        """添加敏感词"""
        file_map = {1: L1_FILE, 2: L2_FILE, 3: L3_FILE}
        list_map = {1: self.l1_words, 2: self.l2_words, 3: self.l3_words}
        if word not in list_map[level]:
            list_map[level].append(word)
            with open(file_map[level], "a", encoding="utf-8") as f:
                f.write(word + "\n")

    def remove_word(self, word: str, level: int = 3):
        """删除敏感词"""
        list_map = {1: self.l1_words, 2: self.l2_words, 3: self.l3_words}
        file_map = {1: L1_FILE, 2: L2_FILE, 3: L3_FILE}
        if word in list_map[level]:
            list_map[level].remove(word)
            self._write_word_file(file_map[level], list_map[level])

    def get_all_words(self) -> dict:
        """获取所有敏感词，按等级分组"""
        return {
            "l1": {"words": self.l1_words, "weight": 10, "label": "高危"},
            "l2": {"words": self.l2_words, "weight": 5, "label": "中危"},
            "l3": {"words": self.l3_words, "weight": 2, "label": "低危"},
        }

    def detect(self, text: str) -> dict:
        """
        检测文本敏感性
        返回: {
            "score": 0~1 (归一化敏感度),
            "label": "normal" | "low" | "medium" | "high",
            "matches": [(词, 等级, 权重), ...],
        }
        """
        if not text or not text.strip():
            return {"score": 0, "label": "normal", "matches": []}

        total_score = 0
        matches = []
        text_lower = text.lower()

        # 各等级检测
        levels = [
            (self.l1_words, 1, 10),
            (self.l2_words, 2, 5),
            (self.l3_words, 3, 2),
        ]

        for words, level, weight in levels:
            for word in words:
                # 精确匹配
                count = text_lower.count(word.lower())
                if count > 0:
                    total_score += count * weight
                    matches.append((word, level, weight, count))

        # 归一化到 0~1
        text_len = len(text)
        normalized = min(1.0, total_score / max(1, text_len) * 100)

        # 标签判定
        if normalized >= 0.6:
            label = "high"
        elif normalized >= 0.3:
            label = "medium"
        elif normalized >= 0.1:
            label = "low"
        else:
            label = "normal"

        return {
            "score": round(normalized, 4),
            "label": label,
            "matches": matches,
            "raw_score": total_score,
        }

    def highlight_sensitive(self, text: str) -> str:
        """高亮文本中的敏感词（返回带标记的文本，用于 Streamlit 展示）"""
        result = text
        levels = [
            (self.l3_words, "🟡"),  # 黄标
            (self.l2_words, "🟠"),  # 橙标
            (self.l1_words, "🔴"),  # 红标
        ]
        for words, marker in levels:
            for word in words:
                if word in result:
                    result = result.replace(word, f"{marker}[{word}]")
        return result


# 全局单例
_default_detector = None


def get_detector() -> SensitiveDetector:
    """获取全局敏感检测器"""
    global _default_detector
    if _default_detector is None:
        _default_detector = SensitiveDetector()
    return _default_detector
