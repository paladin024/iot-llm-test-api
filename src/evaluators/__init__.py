"""评估器模块"""

from .base import BaseEvaluator
from .visual_evaluator import VisualEvaluator
from .analysis_evaluator import AnalysisEvaluator
from .diagnosis_evaluator import DiagnosisEvaluator
from .accuracy_evaluator import AccuracyEvaluator
from .stability_evaluator import StabilityEvaluator
from .time_evaluator import TimeEvaluator

# 导出所有公共类
__all__ = [
    "BaseEvaluator",
    "VisualEvaluator",
    "AnalysisEvaluator",
    "DiagnosisEvaluator",
    "AccuracyEvaluator",
    "StabilityEvaluator",
    "TimeEvaluator",
]


def get_all_evaluators():
    """获取所有评估器"""
    return [
        VisualEvaluator,
        AnalysisEvaluator,
        DiagnosisEvaluator,
        AccuracyEvaluator,
        TimeEvaluator,
        # StabilityEvaluator 是独立指标，不包含在此列表中
    ]
