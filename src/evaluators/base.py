"""评估器基类"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Union

# 使用字符串类型提示避免循环导入


class BaseEvaluator(ABC):
    """评估器基类"""

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}

    @abstractmethod
    def evaluate(self, diagnosis: Any, ground_truth: Any) -> Any:
        """评估诊断结果

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            评分对象
        """
        pass

    def _check_keyword_match(self, text: str, keywords: list) -> float:
        """检查关键词匹配度

        Args:
            text: 待检查文本
            keywords: 关键词列表

        Returns:
            匹配分数 (0-100)
        """
        if not text or not keywords:
            return 0.0

        text_lower = text.lower()
        matched = sum(1 for kw in keywords if kw.lower() in text_lower)
        return (matched / len(keywords)) * 100 if keywords else 0.0

    def _calculate_presence_score(self, text: str, required_items: list) -> float:
        """计算必选项的完整性分数

        Args:
            text: 待检查文本
            required_items: 必选项列表

        Returns:
            完整性分数 (0-100)
        """
        if not text or not required_items:
            return 0.0

        text_lower = text.lower()
        present = sum(1 for item in required_items if item.lower() in text_lower)
        return (present / len(required_items)) * 100 if required_items else 0.0
