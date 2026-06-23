"""
文本敏感性判定模块

采用分级敏感词库 + 加权评分机制，对文本内容进行敏感等级判定。
敏感词分为三个等级（高危/中危/低危），每级有不同的权重分，
最终综合计算归一化得分 (0~1) 并映射到 normal / low / medium / high 四个等级。

词库使用文本文件持久化，支持运行时动态增删词条。
"""

import re
import os
import json

# 敏感词文件路径（相对于项目根目录的 data/dictionaries/ 下）
DICT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "dictionaries")
L1_FILE = os.path.join(DICT_DIR, "sensitive_l1.txt")   # 高危敏感词文件
L2_FILE = os.path.join(DICT_DIR, "sensitive_l2.txt")   # 中危敏感词文件
L3_FILE = os.path.join(DICT_DIR, "sensitive_l3.txt")   # 低危敏感词文件


class SensitiveDetector:
    """敏感内容检测器。

    维护三级敏感词库，提供文本敏感度评分和敏感词高亮功能。
    词库持久化在文本文件中，支持运行时动态添加/删除词条。
    """

    def __init__(self):
        """初始化敏感词库，从文件加载各级敏感词。"""
        self.l1_words = []   # 高危敏感词列表，权重 10
        self.l2_words = []   # 中危敏感词列表，权重 5
        self.l3_words = []   # 低危敏感词列表，权重 2
        self._load_dictionaries()

    def _load_dictionaries(self):
        """从文本文件加载各级敏感词库。

        依次读取 L1/L2/L3 三个等级的词库文件。
        如果所有词库均为空（首次运行），则初始化默认词库。
        """
        os.makedirs(DICT_DIR, exist_ok=True)

        self.l1_words = self._load_word_file(L1_FILE)
        self.l2_words = self._load_word_file(L2_FILE)
        self.l3_words = self._load_word_file(L3_FILE)

        # 如果词库为空，写入默认词示例
        if not self.l1_words and not self.l2_words and not self.l3_words:
            self._init_default_dicts()

    def _init_default_dicts(self):
        """初始化默认敏感词库。

        提供一个基础的敏感词集合作为起始词库，包含：
        - L1 高危：政治敏感核心词（需用户自行补充）
        - L2 中危：暴力/色情/毒品等
        - L3 低危：广告推广类
        """
        # L1 高危词默认空（此类词条需要谨慎添加）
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
        """从文本文件加载词库，每行一个词。

        跳过空行和以 # 开头的注释行。

        Args:
            filepath: 词库文件路径

        Returns:
            list[str]: 词条列表
        """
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
        """将词条列表写入文本文件，每行一个。

        Args:
            filepath: 词库文件路径
            words: 要写入的词条列表
        """
        with open(filepath, "w", encoding="utf-8") as f:
            for w in words:
                f.write(w + "\n")

    def add_word(self, word: str, level: int = 3):
        """向指定等级的词库中添加一个敏感词。

        同时写入内存和对应的文本文件，立即生效。

        Args:
            word: 要添加的敏感词
            level: 敏感等级，1=高危 / 2=中危 / 3=低危（默认）
        """
        file_map = {1: L1_FILE, 2: L2_FILE, 3: L3_FILE}
        list_map = {1: self.l1_words, 2: self.l2_words, 3: self.l3_words}
        if word not in list_map[level]:
            list_map[level].append(word)
            with open(file_map[level], "a", encoding="utf-8") as f:
                f.write(word + "\n")

    def remove_word(self, word: str, level: int = 3):
        """从指定等级的词库中删除一个敏感词。

        同时从内存和文本文件中移除。

        Args:
            word: 要删除的敏感词
            level: 敏感等级，1=高危 / 2=中危 / 3=低危（默认）
        """
        list_map = {1: self.l1_words, 2: self.l2_words, 3: self.l3_words}
        file_map = {1: L1_FILE, 2: L2_FILE, 3: L3_FILE}
        if word in list_map[level]:
            list_map[level].remove(word)
            self._write_word_file(file_map[level], list_map[level])

    def get_all_words(self) -> dict:
        """获取所有敏感词及其等级信息。

        Returns:
            dict: 按等级分组的敏感词数据，格式：
                {
                    "l1": {"words": [...], "weight": 10, "label": "高危"},
                    "l2": {"words": [...], "weight": 5, "label": "中危"},
                    "l3": {"words": [...], "weight": 2, "label": "低危"},
                }
        """
        return {
            "l1": {"words": self.l1_words, "weight": 10, "label": "高危"},
            "l2": {"words": self.l2_words, "weight": 5, "label": "中危"},
            "l3": {"words": self.l3_words, "weight": 2, "label": "低危"},
        }

    def detect(self, text: str) -> dict:
        """检测文本的敏感程度。

        计算流程：
        1. 依次匹配 L1/L2/L3 三级敏感词，每命中一个词累加对应权重
        2. 总得分 = Σ(命中次数 × 权重)
        3. 归一化得分 = min(1.0, 总得分 / 文本长度 × 100)
        4. 根据归一化得分映射到标签

        Args:
            text: 待检测的文本

        Returns:
            dict: 检测结果，包含：
                - score: 归一化敏感度 (0~1)
                - label: 敏感等级 ("normal" / "low" / "medium" / "high")
                - matches: 匹配详情列表 [(词, 等级, 权重, 出现次数), ...]
                - raw_score: 原始加权总分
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
                # 精确匹配（区分大小写后用 lower() 忽略大小写）
                count = text_lower.count(word.lower())
                if count > 0:
                    total_score += count * weight
                    matches.append((word, level, weight, count))

        # 归一化到 0~1（基于文本长度）
        text_len = len(text)
        normalized = min(1.0, total_score / max(1, text_len) * 100)

        # 标签判定阈值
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
        """在文本中用颜色标记标注敏感词。

        不同敏感等级使用不同颜色标记：
        - L1 高危: 🔴 红色标记
        - L2 中危: 🟠 橙色标记
        - L3 低危: 🟡 黄色标记

        Args:
            text: 原始文本

        Returns:
            str: 敏感词被替换为 "[🟡词]" "[🟠词]" "[🔴词]" 格式的标记文本
        """
        result = text
        levels = [
            (self.l3_words, "🟡"),  # 低危 → 黄标
            (self.l2_words, "🟠"),  # 中危 → 橙标
            (self.l1_words, "🔴"),  # 高危 → 红标
        ]
        for words, marker in levels:
            for word in words:
                if word in result:
                    result = result.replace(word, f"{marker}[{word}]")
        return result


# 全局单例
_default_detector = None


def get_detector() -> SensitiveDetector:
    """获取全局唯一的敏感检测器实例。

    使用懒加载模式，首次调用时创建实例并缓存。

    Returns:
        SensitiveDetector: 全局敏感检测器
    """
    global _default_detector
    if _default_detector is None:
        _default_detector = SensitiveDetector()
    return _default_detector
