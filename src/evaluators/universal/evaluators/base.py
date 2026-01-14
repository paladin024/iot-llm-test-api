"""通用评估器基类

支持基于配置的灵活评估
"""

import logging
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
from dataclasses import dataclass

from ....models.diagnosis import DiagnosisResult
from ....models.case import GroundTruth

logger = logging.getLogger(__name__)


@dataclass
class EvaluationContext:
    """评估上下文"""
    diagnosis: DiagnosisResult
    ground_truth: GroundTruth
    language: str = "zh"  # 语言
    config: Optional[Dict[str, Any]] = None  # 额外配置


@dataclass
class CriterionEvaluationResult:
    """单个评估标准的评估结果"""
    name: str  # 标准名称
    score: float  # 得分 0-100
    weight: float  # 权重
    passed: bool  # 是否通过
    details: str  # 详细信息
    method: str  # 使用的评估方法


class BaseUniversalEvaluator(ABC):
    """通用评估器基类

    所有通用评估器的基类，提供通用的评估方法
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化评估器

        Args:
            config: 评估器配置
        """
        self.config = config or {}
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def get_dimension_name(self) -> str:
        """获取评估维度名称"""
        pass

    def evaluate(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth,
                **kwargs) -> Dict[str, Any]:
        """评估单个案例

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注
            **kwargs: 额外参数

        Returns:
            评估结果字典，包含：
                - total: 总分
                - details: 各维度得分
                - criteria_results: 各标准评估结果
        """
        # 创建评估上下文
        context = EvaluationContext(
            diagnosis=diagnosis,
            ground_truth=ground_truth,
            language=kwargs.get("language", "zh"),
            config=kwargs.get("config")
        )

        # 子类实现具体评估逻辑
        return self._evaluate_with_context(context)

    @abstractmethod
    def _evaluate_with_context(self, context: EvaluationContext) -> Dict[str, Any]:
        """使用上下文进行评估（子类实现）"""
        pass

    def evaluate_batch(self, diagnoses: list, ground_truths: list,
                      **kwargs) -> Dict[str, Any]:
        """批量评估

        Args:
            diagnoses: 诊断结果列表
            ground_truths: 真值标注列表
            **kwargs: 额外参数

        Returns:
            批量评估结果
        """
        results = []
        for diagnosis, gt in zip(diagnoses, ground_truths):
            result = self.evaluate(diagnosis, gt, **kwargs)
            results.append(result)

        # 计算平均分
        return self._aggregate_batch_results(results)

    def _aggregate_batch_results(self, results: list) -> Dict[str, Any]:
        """聚合批量评估结果

        Args:
            results: 单次评估结果列表

        Returns:
            聚合后的结果
        """
        if not results:
            return {"total": 0.0, "details": {}, "count": 0}

        total_scores = [r.get("total", 0) for r in results]
        avg_total = sum(total_scores) / len(total_scores)

        # 聚合各维度得分
        all_details = {}
        for result in results:
            for key, value in result.get("details", {}).items():
                if key not in all_details:
                    all_details[key] = []
                all_details[key].append(value)

        avg_details = {
            key: sum(values) / len(values)
            for key, values in all_details.items()
        }

        return {
            "total": avg_total,
            "details": avg_details,
            "count": len(results)
        }


class KeywordBasedEvaluator:
    """基于关键词的评估器

    提供常用的关键词评估方法
    """

    def __init__(self, semantic_matcher=None):
        """初始化

        Args:
            semantic_matcher: 语义匹配器（可选）
        """
        from ..semantic_matcher import SemanticMatcher
        self.semantic_matcher = semantic_matcher or SemanticMatcher()
        self.logger = logging.getLogger(self.__class__.__name__)

    def evaluate_keywords(self, text: str, required: list, optional: list,
                         exclude: list = None) -> CriterionEvaluationResult:
        """评估关键词匹配

        Args:
            text: 要评估的文本
            required: 必需关键词列表
            optional: 可选关键词列表
            exclude: 排除关键词列表

        Returns:
            评估结果
        """
        if not text:
            return CriterionEvaluationResult(
                name="keyword_eval",
                score=0.0,
                weight=1.0,
                passed=False,
                details="文本为空",
                method="keyword"
            )

        text_lower = text.lower()

        # 检查必需关键词
        required_passed = []
        for kw in required:
            # 支持多语言关键词
            if isinstance(kw, dict):
                # {"zh": ["频率"], "en": ["frequency"]}
                matched = any(any(k in text_lower for k in keywords)
                             for keywords in kw.values())
            else:
                matched = kw.lower() in text_lower

            if matched:
                required_passed.append(kw)

        # 如果有必需关键词未匹配，失败
        if len(required_passed) < len(required):
            missing = set(required) - set(required_passed)
            return CriterionEvaluationResult(
                name="keyword_eval",
                score=0.0,
                weight=1.0,
                passed=False,
                details=f"缺少必需关键词: {missing}",
                method="keyword"
            )

        # 检查可选关键词
        optional_passed = []
        for kw in optional:
            if isinstance(kw, dict):
                matched = any(any(k in text_lower for k in keywords)
                             for keywords in kw.values())
            else:
                matched = kw.lower() in text_lower

            if matched:
                optional_passed.append(kw)

        # 检查排除关键词
        exclude_passed = True
        if exclude:
            for kw in exclude:
                if kw.lower() in text_lower:
                    exclude_passed = False
                    break

        if not exclude_passed:
            return CriterionEvaluationResult(
                name="keyword_eval",
                score=0.0,
                weight=1.0,
                passed=False,
                details=f"包含排除关键词",
                method="keyword"
            )

        # 计算分数
        required_score = 1.0  # 必需关键词全过
        optional_score = len(optional_passed) / len(optional) if optional else 1.0
        total_score = (required_score * 0.6 + optional_score * 0.4) * 100

        return CriterionEvaluationResult(
            name="keyword_eval",
            score=total_score,
            weight=1.0,
            passed=True,
            details=f"必需: {len(required_passed)}/{len(required)}, 可选: {len(optional_passed)}/{len(optional)}",
            method="keyword"
        )

    def evaluate_regex(self, text: str, patterns: list) -> CriterionEvaluationResult:
        """评估正则表达式匹配

        Args:
            text: 要评估的文本
            patterns: 正则表达式模式列表，每个模式包含：
                - pattern: 正则表达式
                - score: 匹配得分

        Returns:
            评估结果
        """
        if not text:
            return CriterionEvaluationResult(
                name="regex_eval",
                score=0.0,
                weight=1.0,
                passed=False,
                details="文本为空",
                method="regex"
            )

        total_score = 0
        matched = []

        for pattern_config in patterns:
            pattern = pattern_config.get("pattern", "")
            score = pattern_config.get("score", 0)

            try:
                if re.search(pattern, text, re.IGNORECASE):
                    total_score += score
                    matched.append(pattern)
            except re.error as e:
                self.logger.warning(f"正则表达式错误: {pattern}, {e}")

        return CriterionEvaluationResult(
            name="regex_eval",
            score=min(total_score, 100),
            weight=1.0,
            passed=total_score > 0,
            details=f"匹配 {len(matched)}/{len(patterns)} 个模式",
            method="regex"
        )
