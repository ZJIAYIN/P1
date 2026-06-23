"""
不良信息快速检测模块
采用关键词快筛 + 统计特征综合评分
"""

import re
import math
from collections import Counter


class AbuseDetector:
    """不良信息检测器"""

    def __init__(self):
        # 广告特征关键词
        self.ad_keywords = [
            "加微信", "加V", "加QQ", "微信号", "QQ号", "手机号",
            "免费领取", "免费送", "免费试用", "点击领取", "扫码",
            "限时优惠", "仅此一天", "特价", "打折", "清仓",
            "兼职", "日结", "月入过万", "轻松赚钱", "在家创业",
            "代理", "加盟", "招商", "诚招",
            "点击链接", "复制链接", "https://t.cn", "https://dwz",
            "邀请码", "注册送", "充值送", "首单免费",
            "不学不会", "包教包会", "三天学会", "零基础",
            "减肥", "瘦身", "增高", "丰胸", "壮阳",
            "原单", "高仿", "A货", "复刻",
        ]
        # 恶意特征关键词
        self.malicious_keywords = [
            "去死", "杀了", "弄死", "打死", "砍死",
            "废物", "垃圾人", "脑残", "智障", "傻逼",
            "滚", "滚蛋", "滚开", "闭嘴",
            "操你", "草你", "fuck", "shit",
            "人肉", "开盒", "曝光隐私",
            "我要自杀","我要杀人"
        ]

    def detect(self, text: str) -> dict:
        """
        不良信息检测主接口
        返回: {
            "label": "normal" | "ad" | "spam" | "malicious",
            "score": 0~1,
            "reason": str,
            "features": dict
        }
        """
        if not text or not text.strip():
            return {"label": "normal", "score": 0, "reason": "文本为空", "features": {}}

        # 提取各维度特征
        features = self._extract_features(text)

        # 规则综合评分
        ad_score = self._calc_ad_score(text, features)
        spam_score = self._calc_spam_score(text, features)
        malicious_score = self._calc_malicious_score(text, features)

        scores = {
            "ad": ad_score,
            "spam": spam_score,
            "malicious": malicious_score,
        }

        # 取最高分
        max_label = max(scores, key=scores.get)
        max_score = scores[max_label]

        if max_score >= 0.6:
            label = max_label
            reason = self._get_reason(max_label, features)
        elif max_score >= 0.3:
            label = max_label
            reason = f"存在{max_label}特征（置信度: {max_score:.2f}）"
        else:
            label = "normal"
            reason = "未检测到明显不良信息"

        return {
            "label": label,
            "score": round(max_score, 4),
            "reason": reason,
            "features": features,
            "scores": scores,
        }

    def _extract_features(self, text: str) -> dict:
        """提取文本统计特征"""
        length = len(text)

        # 特殊符号比例
        special_chars = sum(1 for c in text if c in "！？。，、；：""''【】《》（）!?.,;:\"'-=+~@#$%^&*()_/\\|<>{}[]")
        special_ratio = special_chars / max(1, length)

        # 数字比例
        digits = sum(1 for c in text if c.isdigit())
        digit_ratio = digits / max(1, length)

        # 字母比例（英文）
        letters = sum(1 for c in text if c.isascii() and c.isalpha())
        letter_ratio = letters / max(1, length)

        # URL 数量
        url_pattern = re.compile(r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[^\s]*')
        url_count = len(url_pattern.findall(text))

        # QQ 号模式
        qq_pattern = re.compile(r'[1-9]\d{4,10}')
        qq_count = len(qq_pattern.findall(text))

        # 手机号模式
        phone_pattern = re.compile(r'1[3-9]\d{9}')
        phone_count = len(phone_pattern.findall(text))

        # 重复词比例 (连续重复字符)
        repeat_chars = sum(1 for i in range(len(text) - 2) if text[i] == text[i + 1] == text[i + 2])
        repeat_ratio = repeat_chars / max(1, length - 2)

        # 大写字母比例（英文）
        upper = sum(1 for c in text if c.isupper())
        upper_ratio = upper / max(1, letters) if letters > 0 else 0

        # 文本熵（检测乱码）
        entropy = self._calc_entropy(text)

        return {
            "length": length,
            "special_ratio": round(special_ratio, 4),
            "digit_ratio": round(digit_ratio, 4),
            "letter_ratio": round(letter_ratio, 4),
            "url_count": url_count,
            "qq_count": qq_count,
            "phone_count": phone_count,
            "repeat_ratio": round(repeat_ratio, 4),
            "upper_ratio": round(upper_ratio, 4),
            "entropy": round(entropy, 4),
        }

    @staticmethod
    def _calc_entropy(text: str) -> float:
        """计算文本熵（用于检测乱码/无意义文本）"""
        if not text:
            return 0
        counter = Counter(text)
        length = len(text)
        entropy = 0
        for count in counter.values():
            p = count / length
            if p > 0:
                entropy -= p * math.log2(p)
        return entropy

    def _calc_ad_score(self, text: str, features: dict) -> float:
        """计算广告特征得分"""
        score = 0.0
        text_lower = text.lower()

        # 广告关键词命中
        hits = sum(1 for kw in self.ad_keywords if kw.lower() in text_lower)
        score += hits * 0.15

        # 手机号/QQ号特征
        score += features["phone_count"] * 0.3
        score += features["qq_count"] * 0.2

        # URL 密度
        if features["url_count"] > 0:
            url_density = features["url_count"] / max(1, features["length"])
            score += min(0.5, url_density * 5)

        # 数字比例异常高（可能是价格/联系方式）
        if features["digit_ratio"] > 0.1:
            score += 0.2

        return min(1.0, score)

    def _calc_spam_score(self, text: str, features: dict) -> float:
        """计算垃圾信息得分"""
        score = 0.0

        # 特殊符号比例过高
        if features["special_ratio"] > 0.3:
            score += 0.4
        elif features["special_ratio"] > 0.15:
            score += 0.2

        # 重复字符比例过高
        if features["repeat_ratio"] > 0.1:
            score += 0.3

        # 文本熵异常（太低=重复文本，太高=随机乱码）
        if features["entropy"] < 2.0 or features["entropy"] > 6.0:
            score += 0.3

        # 字母比例异常（中文文本中英文占比过高）
        if features["letter_ratio"] > 0.5:
            score += 0.4

        # 大写占比异常（全大写可能是垃圾广告）
        if features["upper_ratio"] > 0.8 and features["letter_ratio"] > 0.3:
            score += 0.3

        return min(1.0, score)

    def _calc_malicious_score(self, text: str, features: dict) -> float:
        """计算恶意内容得分"""
        score = 0.0
        text_lower = text.lower()

        # 恶意关键词命中
        hits = sum(1 for kw in self.malicious_keywords if kw.lower() in text_lower)
        score += hits * 0.75

        # 攻击性标点（大量感叹号/问号可能是情绪化攻击）
        exclamation = text.count("！") + text.count("!")
        if exclamation > 3:
            score += min(0.3, exclamation * 0.05)

        return min(1.0, score)

    @staticmethod
    def _get_reason(label: str, features: dict) -> str:
        """生成判定理由"""
        reasons = {
            "ad": "检测到广告特征",
            "spam": "检测到垃圾信息特征",
            "malicious": "检测到恶意内容特征",
        }
        base = reasons.get(label, "")
        details = []
        if features.get("url_count", 0) > 0:
            details.append(f"包含 {features['url_count']} 个链接")
        if features.get("phone_count", 0) > 0:
            details.append("包含手机号")
        if features.get("qq_count", 0) > 0:
            details.append("包含QQ号")
        if features.get("special_ratio", 0) > 0.3:
            details.append("特殊符号比例偏高")
        if details:
            base += f"（{'，'.join(details)}）"
        return base


# 全局单例
_default_detector = None


def get_detector() -> AbuseDetector:
    """获取全局不良信息检测器"""
    global _default_detector
    if _default_detector is None:
        _default_detector = AbuseDetector()
    return _default_detector
