"""文本处理工具类"""

import re
from typing import List, Tuple


class TextUtils:
    """文本处理工具类"""

    @staticmethod
    def extract_keywords(text: str, top_n: int = 10) -> List[str]:
        """提取关键词"""
        if not text:
            return []

        # 简单的关键词提取（基于专业术语）
        keywords = []
        patterns = [
            r'频率[^\s，。]{0,5}',
            r'幅值[^\s，。]{0,5}',
            r'相位[^\s，。]{0,5}',
            r'振动[^\s，。]{0,5}',
            r'波形[^\s，。]{0,5}',
            r'频谱[^\s，。]{0,5}',
            r'趋势[^\s，。]{0,5}',
            r'故障[^\s，。]{0,5}',
            r'异常[^\s，。]{0,5}',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            keywords.extend(matches)

        return list(set(keywords))[:top_n]

    @staticmethod
    def calculate_similarity(text1: str, text2: str) -> float:
        """计算文本相似度（简单的Jaccard相似度）"""
        if not text1 or not text2:
            return 0.0

        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union) if union else 0.0

    @staticmethod
    def parse_probability(text: str) -> float:
        """从文本中解析概率值"""
        # 匹配 "XX%" 格式
        match = re.search(r'(\d+)%', text)
        if match:
            return float(match.group(1)) / 100

        # 匹配 "0.XX" 格式
        match = re.search(r'([01]\.\d+)', text)
        if match:
            return float(match.group(1))

        return None

    @staticmethod
    def extract_fault_type(text: str) -> str:
        """提取故障类型"""
        # 常见故障类型模式
        fault_patterns = [
            r'([^，。]{2,10}?摩擦)',
            r'([^，。]{2,10}?不平衡)',
            r'([^，。]{2,10}?磨损)',
            r'([^，。]{2,10}?松动)',
            r'([^，。]{2,10}?故障)',
        ]

        for pattern in fault_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()

        return ""

    @staticmethod
    def extract_severity(text: str) -> str:
        """提取严重程度"""
        severity_map = {"低": 1, "中": 2, "高": 3}

        for severity in severity_map.keys():
            if severity in text:
                return severity

        return "中"  # 默认中等
