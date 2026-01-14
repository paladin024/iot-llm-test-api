"""通用评估框架

支持可配置、多语言、LLM辅助的评估框架
"""

from typing import Dict, Optional

from .config import (
    EvaluationProfile,
    EvaluationCriteria,
    DimensionConfig,
    EvaluationProfileBuilder,
    ConfigLoader,
    ConfigManager
)
from .llm_evaluator import (
    LLMEvaluator,
    LLMEvaluationResult,
    MultiCriteriaLLMEvaluator
)
from .semantic_matcher import (
    SemanticMatcher,
    SemanticMatch,
    MultilingualTextProcessor
)
from .evaluators.base import (
    BaseUniversalEvaluator,
    EvaluationContext,
    CriterionEvaluationResult
)
from .evaluators.universal_evaluators import (
    UniversalFeatureExtractor,
    UniversalReasoningEvaluator,
    UniversalDiagnosisEvaluator,
    UniversalEvaluatorFactory,
    DimensionScore
)

__all__ = [
    # 配置
    "EvaluationProfile",
    "EvaluationCriteria",
    "DimensionConfig",
    "EvaluationProfileBuilder",
    "ConfigLoader",
    "ConfigManager",

    # LLM评估
    "LLMEvaluator",
    "LLMEvaluationResult",
    "MultiCriteriaLLMEvaluator",

    # 语义匹配
    "SemanticMatcher",
    "SemanticMatch",
    "MultilingualTextProcessor",

    # 评估器
    "BaseUniversalEvaluator",
    "EvaluationContext",
    "CriterionEvaluationResult",
    "UniversalFeatureExtractor",
    "UniversalReasoningEvaluator",
    "UniversalDiagnosisEvaluator",
    "UniversalEvaluatorFactory",
    "DimensionScore"
]


# 便捷函数
def create_universal_engine(config_path: Optional[str] = None,
                            llm_config: Optional[Dict] = None):
    """创建通用评估引擎

    Args:
        config_path: 配置文件路径
        llm_config: LLM配置

    Returns:
        UniversalEvaluationEngine实例
    """
    from .engine import UniversalEvaluationEngine
    return UniversalEvaluationEngine(config_path, llm_config)


def load_default_profile() -> EvaluationProfile:
    """加载默认评估配置"""
    loader = ConfigLoader()
    return loader.load_default_profile()


def create_profile(domain: str = "general") -> EvaluationProfileBuilder:
    """创建评估配置

    Args:
        domain: 领域

    Returns:
        EvaluationProfileBuilder实例
    """
    return EvaluationProfileBuilder(
        profile_name=f"{domain}_profile",
        domain=domain
    )
