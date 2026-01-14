"""通用评估引擎

集成所有评估器，提供统一的评估接口
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from .config import ConfigManager, EvaluationProfile
from .evaluators.universal_evaluators import UniversalEvaluatorFactory
from .llm_evaluator import LLMEvaluator
from .semantic_matcher import MultilingualTextProcessor
from ....models.diagnosis import DiagnosisResult
from ....models.case import GroundTruth

logger = logging.getLogger(__name__)


@dataclass
class UniversalEvaluationResult:
    """通用评估结果"""
    # 总分
    total_score: float = 0.0

    # 各维度得分
    dimension_scores: Dict[str, float] = field(default_factory=dict)

    # 详细评分
    detail_scores: Dict[str, Dict[str, float]] = field(default_factory=dict)

    # 各标准评估结果
    criteria_results: Dict[str, List] = field(default_factory=dict)

    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)


class UniversalEvaluationEngine:
    """通用评估引擎

    支持可配置、多语言、LLM辅助的评估
    """

    def __init__(self, config_path: Optional[str] = None,
                 llm_config: Optional[Dict] = None):
        """初始化评估引擎

        Args:
            config_path: 评估配置文件路径
            llm_config: LLM配置（可选）
        """
        # 加载配置
        self.config_manager = ConfigManager()
        if config_path:
            self.profile = self.config_manager.load_profile(config_path)
        else:
            self.profile = self.config_manager.load_default_profile()

        # 初始化LLM评估器
        if llm_config:
            self.llm_evaluator = LLMEvaluator(llm_config)
        else:
            self.llm_evaluator = None

        # 初始化文本处理器
        self.text_processor = MultilingualTextProcessor()

        # 创建评估器
        self.evaluators: Dict[str, Any] = {}
        for dimension in self.profile.dimensions:
            if dimension.enabled:
                evaluator_config = {
                    "llm_evaluator": self.llm_evaluator,
                    **self.profile.global_settings
                }
                self.evaluators[dimension.name] = UniversalEvaluatorFactory.create_evaluator(
                    dimension.name,
                    evaluator_config
                )

        self.logger = logging.getLogger(self.__class__.__name__)

    def evaluate_case(self, diagnosis: DiagnosisResult,
                     ground_truth: GroundTruth) -> UniversalEvaluationResult:
        """评估单个案例

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            UniversalEvaluationResult
        """
        result = UniversalEvaluationResult()
        result.metadata["case_id"] = diagnosis.case_id

        # 检测语言
        language = self.text_processor.detect_language(
            (diagnosis.graph_features or "") +
            (diagnosis.causal_reasoning or "") +
            (diagnosis.diagnosis or "")
        )
        result.metadata["language"] = language

        # 评估各维度
        total_weighted_sum = 0.0
        total_weight = 0.0

        for dimension in self.profile.dimensions:
            if not dimension.enabled:
                continue

            evaluator = self.evaluators.get(dimension.name)
            if not evaluator:
                self.logger.warning(f"未找到评估器: {dimension.name}")
                continue

            # 执行评估
            try:
                eval_result = evaluator.evaluate(diagnosis, ground_truth, language=language)

                # 保存结果
                result.dimension_scores[dimension.name] = eval_result["total"]
                result.detail_scores[dimension.name] = eval_result.get("details", {})
                result.criteria_results[dimension.name] = eval_result.get("criteria_results", [])

                # 累加加权总分
                total_weighted_sum += eval_result["total"] * dimension.weight
                total_weight += dimension.weight

            except Exception as e:
                self.logger.error(f"评估维度 {dimension.name} 失败: {e}")
                result.dimension_scores[dimension.name] = 0.0

        # 计算总分
        result.total_score = total_weighted_sum / total_weight if total_weight > 0 else 0.0

        return result

    def evaluate_batch(self, diagnoses: List[DiagnosisResult],
                      ground_truths: List[GroundTruth]) -> UniversalEvaluationResult:
        """批量评估

        Args:
            diagnoses: 诊断结果列表
            ground_truths: 真值标注列表

        Returns:
            聚合后的评估结果
        """
        results = []
        for diagnosis, gt in zip(diagnoses, ground_truths):
            try:
                result = self.evaluate_case(diagnosis, gt)
                results.append(result)
            except Exception as e:
                self.logger.error(f"评估案例 {diagnosis.case_id} 失败: {e}")

        if not results:
            return UniversalEvaluationResult()

        # 聚合结果
        aggregated = UniversalEvaluationResult()
        aggregated.metadata["case_count"] = len(results)

        # 计算平均总分
        aggregated.total_score = sum(r.total_score for r in results) / len(results)

        # 聚合各维度得分
        for dimension in self.profile.dimensions:
            if dimension.enabled:
                dimension_scores = [r.dimension_scores.get(dimension.name, 0) for r in results]
                avg_score = sum(dimension_scores) / len(dimension_scores) if dimension_scores else 0
                aggregated.dimension_scores[dimension.name] = avg_score

        # 聚合详细评分
        for dimension in self.profile.dimensions:
            if dimension.enabled:
                detail_results = {}
                for result in results:
                    for key, value in result.detail_scores.get(dimension.name, {}).items():
                        if key not in detail_results:
                            detail_results[key] = []
                        detail_results[key].append(value)

                aggregated.detail_scores[dimension.name] = {
                    key: sum(values) / len(values)
                    for key, values in detail_results.items()
                }

        return aggregated


def create_evaluation_engine(config_path: Optional[str] = None,
                            enable_llm: bool = True,
                            llm_model: str = "gpt-4o") -> UniversalEvaluationEngine:
    """创建评估引擎的便捷函数

    Args:
        config_path: 配置文件路径
        enable_llm: 是否启用LLM评估
        llm_model: LLM模型名称

    Returns:
        UniversalEvaluationEngine实例
    """
    llm_config = None
    if enable_llm:
        llm_config = {
            "model": llm_model,
            "enabled": True
        }

    return UniversalEvaluationEngine(config_path, llm_config)
