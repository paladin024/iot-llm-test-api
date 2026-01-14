"""评分数据模型"""

from dataclasses import dataclass, field


@dataclass
class VisualScore:
    """视觉部分评分"""
    completeness: float = 0.0    # 特征完整性 (30%)
    accuracy: float = 0.0        # 特征准确性 (30%)
    detail: float = 0.0           # 特征详细度 (20%)
    reference: float = 0.0        # 图谱引用 (10%)
    no_fabrication: float = 0.0   # 无臆造 (10%)
    total: float = 0.0

    def calculate_total(self, weights: dict = None) -> float:
        """计算总分"""
        w = weights or {
            "completeness": 0.3,
            "accuracy": 0.3,
            "detail": 0.2,
            "reference": 0.1,
            "no_fabrication": 0.1
        }
        self.total = (
            self.completeness * w["completeness"] +
            self.accuracy * w["accuracy"] +
            self.detail * w["detail"] +
            self.reference * w["reference"] +
            self.no_fabrication * w["no_fabrication"]
        )
        return self.total


@dataclass
class AnalysisScore:
    """分析部分评分"""
    logic: float = 0.0           # 推理逻辑 (30%)
    evidence: float = 0.0        # 证据充分性 (25%)
    closure: float = 0.0          # 逻辑闭环 (25%)
    no_fabrication: float = 0.0   # 无捏造 (20%)
    total: float = 0.0

    def calculate_total(self, weights: dict = None) -> float:
        """计算总分"""
        w = weights or {
            "logic": 0.3,
            "evidence": 0.25,
            "closure": 0.25,
            "no_fabrication": 0.2
        }
        self.total = (
            self.logic * w["logic"] +
            self.evidence * w["evidence"] +
            self.closure * w["closure"] +
            self.no_fabrication * w["no_fabrication"]
        )
        return self.total


@dataclass
class DiagnosisScore:
    """诊断部分评分"""
    format: float = 0.0          # 结论格式 (15%)
    fault_type: float = 0.0      # 故障类型 (25%)
    severity: float = 0.0        # 严重程度 (15%)
    suggestions: float = 0.0     # 建议措施 (25%)
    uniqueness: float = 0.0      # 唯一性 (10%)
    probability: float = 0.0     # 概率合理 (10%)
    total: float = 0.0

    def calculate_total(self, weights: dict = None) -> float:
        """计算总分"""
        w = weights or {
            "format": 0.15,
            "fault_type": 0.25,
            "severity": 0.15,
            "suggestions": 0.25,
            "uniqueness": 0.1,
            "probability": 0.1
        }
        self.total = (
            self.format * w["format"] +
            self.fault_type * w["fault_type"] +
            self.severity * w["severity"] +
            self.suggestions * w["suggestions"] +
            self.uniqueness * w["uniqueness"] +
            self.probability * w["probability"]
        )
        return self.total


@dataclass
class AccuracyScore:
    """准确性评分（PRF指标）"""
    precision: float = 0.0      # 精确率
    recall: float = 0.0         # 召回率
    f1_score: float = 0.0       # F1分数
    correct_count: int = 0      # 正确数量
    total_count: int = 0        # 总数量

    def calculate_from_confusion_matrix(self, tp: int, fp: int, fn: int):
        """从混淆矩阵计算指标"""
        self.total_count = tp + fn
        self.correct_count = tp

        # Precision = TP / (TP + FP)
        self.precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0

        # Recall = TP / (TP + FN)
        self.recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

        # F1-Score
        if self.precision + self.recall > 0:
            self.f1_score = 2 * (self.precision * self.recall) / (self.precision + self.recall)
        else:
            self.f1_score = 0.0

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1_score": round(self.f1_score, 4),
            "correct_count": self.correct_count,
            "total_count": self.total_count
        }


@dataclass
class StabilityScore:
    """稳定性部分评分（独立指标，不影响总分）"""
    consistency: float = 0.0       # 结论一致性 (50%)
    reproducibility: float = 0.0    # 结果可重复性 (50%)
    total: float = 0.0

    def calculate_total(self, weights: dict = None) -> float:
        """计算总分"""
        w = weights or {"consistency": 0.5, "reproducibility": 0.5}
        self.total = (
            self.consistency * w.get("consistency", 0.5) +
            self.reproducibility * w.get("reproducibility", 0.5)
        )
        return self.total


@dataclass
class TimeScore:
    """诊断时间评分"""
    avg_time: float = 0.0          # 平均时间（秒）
    max_time: float = 0.0          # 最长时间（秒）
    min_time: float = 0.0          # 最短时间（秒）
    total: float = 0.0

    def calculate_total(self, target_time: float = 30.0) -> float:
        """计算总分

        评分标准：
        - <= target_time: 100分
        - target_time ~ 2*target_time: 线性降分到50分
        - > 2*target_time: 线性降分到0分

        Args:
            target_time: 目标时间（秒），默认30秒
        """
        if self.avg_time <= target_time:
            self.total = 100.0
        elif self.avg_time <= 2 * target_time:
            # 线性降分：100 -> 50
            ratio = (self.avg_time - target_time) / target_time
            self.total = 100.0 - ratio * 50.0
        else:
            # 线性降分：50 -> 0
            excess = self.avg_time - 2 * target_time
            ratio = min(excess / target_time, 1.0)
            self.total = 50.0 * (1.0 - ratio)

        return max(0.0, self.total)
