"""数学计算工具类"""

from typing import List, Tuple


class MathUtils:
    """数学计算工具类"""

    @staticmethod
    def calculate_f1(precision: float, recall: float) -> float:
        """计算F1分数"""
        if precision + recall == 0:
            return 0.0
        return 2 * (precision * recall) / (precision + recall)

    @staticmethod
    def calculate_weighted_score(scores: List[float], weights: List[float]) -> float:
        """计算加权平均分"""
        if len(scores) != len(weights):
            raise ValueError("scores和weights长度必须相同")

        if not scores:
            return 0.0

        total_weight = sum(weights)
        if total_weight == 0:
            return sum(scores) / len(scores)

        return sum(s * w for s, w in zip(scores, weights)) / total_weight

    @staticmethod
    def calculate_std_dev(values: List[float]) -> float:
        """计算标准差"""
        if not values:
            return 0.0

        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance ** 0.5

    @staticmethod
    def normalize_score(score: float, min_val: float = 0, max_val: float = 100) -> float:
        """归一化分数到指定范围"""
        if max_val == min_val:
            return min_val
        return (score - min_val) / (max_val - min_val) * 100

    @staticmethod
    def calculate_confusion_matrix(predictions: List[str], ground_truths: List[str],
                                 positive_class: str = None) -> Tuple[int, int, int, int]:
        """计算混淆矩阵

        Returns:
            (TP, TN, FP, FN)
        """
        tp = tn = fp = fn = 0

        for pred, gt in zip(predictions, ground_truths):
            if pred == gt:
                if pred == positive_class:
                    tp += 1
                else:
                    tn += 1
            else:
                if pred == positive_class:
                    fp += 1
                else:
                    fn += 1

        return tp, tn, fp, fn
