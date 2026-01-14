"""数据模型模块"""

from .case import Case, GroundTruth
from .model import Model
from .diagnosis import DiagnosisResult
from .evaluation import EvaluationResult, CaseDetail, ErrorCase
from .score import VisualScore, AnalysisScore, DiagnosisScore, AccuracyScore

__all__ = [
    "Case",
    "GroundTruth",
    "Model",
    "DiagnosisResult",
    "EvaluationResult",
    "CaseDetail",
    "ErrorCase",
    "VisualScore",
    "AnalysisScore",
    "DiagnosisScore",
    "AccuracyScore",
]
