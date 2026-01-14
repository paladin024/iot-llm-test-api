"""评估结果数据模型"""

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime
from .score import VisualScore, AnalysisScore, DiagnosisScore, AccuracyScore, StabilityScore, TimeScore


@dataclass
class CaseDetail:
    """单个案例的详细评估"""
    case_id: str
    visual_score: float = 0.0
    analysis_score: float = 0.0
    diagnosis_score: float = 0.0
    is_correct: bool = False
    predicted_fault: str = ""
    ground_truth_fault: str = ""
    error_message: str = ""
    raw_diagnosis: str = ""  # 新增：保存原始诊断输出用于调试

    # 多次调用支持（新增）
    repeat_calls: int = 1  # 调用次数
    raw_results: Optional[List[str]] = None  # 原始输出列表
    consistency_score: float = 1.0  # 一致性分数（0-1）


@dataclass
class ErrorCase:
    """错误案例"""
    case_id: str
    error_type: str
    expected: str
    actual: str
    analysis: str = ""


@dataclass
class EvaluationResult:
    """评估结果"""
    model: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    total_cases: int = 0

    # 各维度得分
    visual_score: float = 0.0
    analysis_score: float = 0.0
    diagnosis_score: float = 0.0
    accuracy_score: float = 0.0
    total_score: float = 0.0

    # 详细评分
    visual_detail: Optional[VisualScore] = None
    analysis_detail: Optional[AnalysisScore] = None
    diagnosis_detail: Optional[DiagnosisScore] = None
    accuracy_detail: Optional[AccuracyScore] = None

    # 稳定性评估（影响总分）
    stability_score: float = 0.0
    stability_detail: Optional[StabilityScore] = None

    # 时间评估（独立指标，不影响总分）
    time_score: float = 0.0
    time_detail: Optional[TimeScore] = None

    # 案例详情
    case_details: List[CaseDetail] = field(default_factory=list)
    error_cases: List[ErrorCase] = field(default_factory=list)

    def calculate_total(self, weights: dict = None) -> float:
        """计算总分"""
        w = weights or {
            "visual": 0.25,
            "analysis": 0.25,
            "diagnosis": 0.25,
            "accuracy": 0.25
        }

        # 基础四维度得分
        total = (
            self.visual_score * w.get("visual", 0.25) +
            self.analysis_score * w.get("analysis", 0.25) +
            self.diagnosis_score * w.get("diagnosis", 0.25) +
            self.accuracy_score * w.get("accuracy", 0.25)
        )

        # 如果包含稳定性权重，加入计算
        if "stability" in w:
            total += self.stability_score * w["stability"]

        self.total_score = total
        return self.total_score

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "model": self.model,
            "timestamp": self.timestamp,
            "total_cases": self.total_cases,
            "total_score": round(self.total_score, 2),
            "scores": {
                "visual": {
                    "total": round(self.visual_score, 2),
                    "detail": self.visual_detail.to_dict() if self.visual_detail else {}
                },
                "analysis": {
                    "total": round(self.analysis_score, 2),
                    "detail": self.analysis_detail.to_dict() if self.analysis_detail else {}
                },
                "diagnosis": {
                    "total": round(self.diagnosis_score, 2),
                    "detail": self.diagnosis_detail.to_dict() if self.diagnosis_detail else {}
                },
                "accuracy": {
                    "total": round(self.accuracy_score, 2),
                    "detail": self.accuracy_detail.to_dict() if self.accuracy_detail else {}
                }
            },
            "case_details": [
                {
                    "case_id": c.case_id,
                    "visual_score": round(c.visual_score, 2),
                    "analysis_score": round(c.analysis_score, 2),
                    "diagnosis_score": round(c.diagnosis_score, 2),
                    "is_correct": c.is_correct
                }
                for c in self.case_details
            ],
            "error_cases": [
                {
                    "case_id": e.case_id,
                    "error_type": e.error_type,
                    "expected": e.expected,
                    "actual": e.actual
                }
                for e in self.error_cases
            ]
        }
