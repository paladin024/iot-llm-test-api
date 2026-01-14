"""通用评估器实现

包含所有评估维度的通用实现
"""

import re
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from .base import (
    BaseUniversalEvaluator, EvaluationContext, CriterionEvaluationResult,
    KeywordBasedEvaluator
)
from ..llm_evaluator import LLMEvaluator
from ..semantic_matcher import SemanticMatcher, MultilingualTextProcessor
from ....models.diagnosis import DiagnosisResult
from ....models.case import GroundTruth

logger = logging.getLogger(__name__)


@dataclass
class DimensionScore:
    """维度评分"""
    total: float = 0.0  # 总分
    details: Dict[str, float] = field(default_factory=dict)  # 各项得分
    criteria_results: List[CriterionEvaluationResult] = field(default_factory=list)


class UniversalFeatureExtractor(BaseUniversalEvaluator):
    """通用特征提取评估器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.keyword_evaluator = KeywordBasedEvaluator()
        self.semantic_matcher = SemanticMatcher()
        self.text_processor = MultilingualTextProcessor()

        # 初始化LLM评估器（如果配置了）
        llm_config = self.config.get("llm_evaluator") if self.config else None
        if llm_config and llm_config.get("enabled", False):
            self.llm_evaluator = LLMEvaluator(llm_config)
        else:
            self.llm_evaluator = None

    def get_dimension_name(self) -> str:
        return "visual"

    def _evaluate_with_context(self, context: EvaluationContext) -> Dict[str, Any]:
        """评估特征提取质量"""
        results = []
        text = context.diagnosis.graph_features or ""

        # 1. 特征完整性评估
        completeness_result = self._evaluate_completeness(text, context)
        results.append(completeness_result)

        # 2. 特征准确性评估
        accuracy_result = self._evaluate_accuracy(text, context)
        results.append(accuracy_result)

        # 3. 特征详细度评估
        detail_result = self._evaluate_detail(text, context)
        results.append(detail_result)

        # 4. 图谱引用评估
        reference_result = self._evaluate_reference(text, context)
        results.append(reference_result)

        # 5. 无臆造评估
        fabrication_result = self._evaluate_no_fabrication(text, context)
        results.append(fabrication_result)

        # 计算总分
        total_score = self._calculate_total_score(results)

        return {
            "total": total_score,
            "details": {r.name: r.score for r in results},
            "criteria_results": results
        }

    def _evaluate_completeness(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估特征完整性"""
        # 多语言关键词配置
        required_keywords = [
            {"zh": ["频率", "幅值", "波形", "频谱"], "en": ["frequency", "amplitude", "waveform", "spectrum"]}
        ]
        optional_keywords = [
            {"zh": ["相位", "趋势", "峰值"], "en": ["phase", "trend", "peak"]}
        ]

        result = self.keyword_evaluator.evaluate_keywords(
            text, required_keywords, optional_keywords
        )
        result.name = "feature_completeness"
        return result

    def _evaluate_accuracy(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估特征准确性 - 使用LLM或语义匹配"""
        if self.llm_evaluator:
            # 使用LLM评估
            prompt = self.config.get("accuracy_prompt", """
评估以下特征提取的准确性：

**诊断结果**：
{diagnosis}

**专家标注的特征**：
{ground_truth}

请给出0-100分的评分和理由。
""")

            llm_result = self.llm_evaluator.evaluate(
                prompt,
                diagnosis=text,
                ground_truth=", ".join(context.ground_truth.features)
            )

            return CriterionEvaluationResult(
                name="feature_accuracy",
                score=llm_result.score,
                weight=0.3,
                passed=llm_result.score >= 60,
                details=llm_result.reasoning,
                method="llm"
            )
        else:
            # 使用语义匹配
            matched = 0
            for feature in context.ground_truth.features:
                match_result = self.semantic_matcher.match(text, feature)
                if match_result.matched:
                    matched += 1

            score = (matched / len(context.ground_truth.features)) * 100 if context.ground_truth.features else 0

            return CriterionEvaluationResult(
                name="feature_accuracy",
                score=score,
                weight=0.3,
                passed=score >= 60,
                details=f"匹配 {matched}/{len(context.ground_truth.features)} 个特征",
                method="semantic"
            )

    def _evaluate_detail(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估特征详细度"""
        if not text:
            return CriterionEvaluationResult(
                name="feature_detail",
                score=0.0,
                weight=0.2,
                passed=False,
                details="文本为空",
                method="keyword"
            )

        # 长度分数
        min_length = 100
        length_score = min(len(text) / min_length, 1.0) * 30 if min_length else 0

        # 关键词分数
        detail_keywords = [
            {"zh": ["具体", "数值", "显示"], "en": ["specific", "value", "shows"]}
        ]
        keyword_count = 0
        for kw_group in detail_keywords:
            for lang_keywords in kw_group.values():
                keyword_count += sum(1 for kw in lang_keywords if kw in text.lower())

        keyword_score = min(keyword_count * 10, 70)

        total_score = length_score + keyword_score

        return CriterionEvaluationResult(
            name="feature_detail",
            score=total_score,
            weight=0.2,
            passed=total_score >= 50,
            details=f"长度: {len(text)}字, 关键词: {keyword_count}个",
            method="keyword"
        )

    def _evaluate_reference(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估图谱引用"""
        reference_patterns = [
            {"zh": ["图", "图片", "图谱"], "en": ["figure", "image", "graph", "chart"]}
        ]

        for pattern_group in reference_patterns:
            for lang_keywords in pattern_group.values():
                if any(kw in text.lower() for kw in lang_keywords):
                    return CriterionEvaluationResult(
                        name="image_reference",
                        score=100.0,
                        weight=0.1,
                        passed=True,
                        details="检测到图谱引用",
                        method="keyword"
                    )

        return CriterionEvaluationResult(
            name="image_reference",
            score=0.0,
            weight=0.1,
            passed=False,
            details="未检测到图谱引用",
            method="keyword"
        )

    def _evaluate_no_fabrication(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估无臆造"""
        # 检查是否包含合理的专业术语
        valid_terms = [
            {"zh": ["频率", "幅值", "相位"], "en": ["frequency", "amplitude", "phase"]}
        ]

        term_count = 0
        for term_group in valid_terms:
            for lang_terms in term_group.values():
                term_count += sum(1 for term in lang_terms if term in text.lower())

        threshold = 3
        score = min((term_count / threshold) * 100, 100) if term_count > 0 else 0

        return CriterionEvaluationResult(
            name="no_fabrication",
            score=score,
            weight=0.1,
            passed=term_count >= threshold,
            details=f"专业术语数量: {term_count}",
            method="keyword"
        )

    def _calculate_total_score(self, results: List[CriterionEvaluationResult]) -> float:
        """计算总分"""
        weighted_sum = sum(r.score * r.weight for r in results)
        total_weight = sum(r.weight for r in results)
        return weighted_sum / total_weight if total_weight > 0 else 0


class UniversalReasoningEvaluator(BaseUniversalEvaluator):
    """通用分析推理评估器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.keyword_evaluator = KeywordBasedEvaluator()

        llm_config = self.config.get("llm_evaluator") if self.config else None
        if llm_config and llm_config.get("enabled", False):
            self.llm_evaluator = LLMEvaluator(llm_config)
        else:
            self.llm_evaluator = None

    def get_dimension_name(self) -> str:
        return "analysis"

    def _evaluate_with_context(self, context: EvaluationContext) -> Dict[str, Any]:
        """评估分析推理质量"""
        results = []
        text = context.diagnosis.causal_reasoning or ""

        # 1. 推理逻辑评估
        logic_result = self._evaluate_logic(text, context)
        results.append(logic_result)

        # 2. 证据充分性评估
        evidence_result = self._evaluate_evidence(text, context)
        results.append(evidence_result)

        # 3. 逻辑闭环评估
        closure_result = self._evaluate_closure(text, context)
        results.append(closure_result)

        # 4. 无捏造评估
        fabrication_result = self._evaluate_no_fabrication(text, context)
        results.append(fabrication_result)

        total_score = sum(r.score * r.weight for r in results) / sum(r.weight for r in results)

        return {
            "total": total_score,
            "details": {r.name: r.score for r in results},
            "criteria_results": results
        }

    def _evaluate_logic(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估推理逻辑"""
        logic_keywords = [
            {"zh": ["因此", "所以", "由于", "因为"], "en": ["therefore", "because", "due to"]}
        ]

        keyword_count = 0
        for kw_group in logic_keywords:
            for lang_keywords in kw_group.values():
                keyword_count += sum(1 for kw in lang_keywords if kw in text.lower())

        # 检查推理步骤
        step_keywords = ["首先", "其次", "然后", "最后", "first", "second", "then", "finally"]
        step_count = sum(1 for kw in step_keywords if kw in text.lower())

        score = min(((keyword_count + step_count * 2) / 10) * 100, 100)

        return CriterionEvaluationResult(
            name="reasoning_logic",
            score=score,
            weight=0.3,
            passed=score >= 50,
            details=f"逻辑词: {keyword_count}, 步骤词: {step_count}",
            method="keyword"
        )

    def _evaluate_evidence(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估证据充分性"""
        evidence_keywords = [
            {"zh": ["从图谱", "显示", "表明"], "en": ["from graph", "shows", "indicates"]}
        ]

        evidence_count = 0
        for kw_group in evidence_keywords:
            for lang_keywords in kw_group.values():
                evidence_count += sum(1 for kw in lang_keywords if kw in text.lower())

        length_score = min(len(text) / 200, 1.0) * 50
        evidence_score = min(evidence_count * 12.5, 50)

        total_score = length_score + evidence_score

        return CriterionEvaluationResult(
            name="evidence_sufficiency",
            score=total_score,
            weight=0.25,
            passed=total_score >= 50,
            details=f"长度: {len(text)}, 证据词: {evidence_count}",
            method="keyword"
        )

    def _evaluate_closure(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估逻辑闭环"""
        closure_keywords = [
            {"zh": ["综上", "因此", "结论"], "en": ["in conclusion", "therefore", "conclusion"]}
        ]

        has_closure = any(
            any(kw in text.lower() for kw in keywords)
            for kw_group in closure_keywords
            for keywords in kw_group.values()
        )

        score = 100 if has_closure else 50

        return CriterionEvaluationResult(
            name="logical_closure",
            score=score,
            weight=0.25,
            passed=has_closure,
            details="有闭环" if has_closure else "无明确结论",
            method="keyword"
        )

    def _evaluate_no_fabrication(self, text: str, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估无捏造"""
        if not context.ground_truth.reasoning:
            return CriterionEvaluationResult(
                name="no_fabrication",
                score=70.0,  # 默认分数
                weight=0.2,
                passed=True,
                details="无真值参考，使用默认分数",
                method="default"
            )

        # 简单的相似度计算
        gt_words = set(context.ground_truth.reasoning.lower().split())
        text_words = set(text.lower().split())
        overlap = gt_words & text_words

        similarity = len(overlap) / len(gt_words) if gt_words else 0
        score = min(similarity * 100, 100)

        return CriterionEvaluationResult(
            name="no_fabrication",
            score=score,
            weight=0.2,
            passed=score >= 50,
            details=f"相似度: {similarity:.2f}",
            method="similarity"
        )


class UniversalDiagnosisEvaluator(BaseUniversalEvaluator):
    """通用诊断结论评估器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.keyword_evaluator = KeywordBasedEvaluator()
        self.semantic_matcher = SemanticMatcher()

    def get_dimension_name(self) -> str:
        return "diagnosis"

    def _evaluate_with_context(self, context: EvaluationContext) -> Dict[str, Any]:
        """评估诊断结论质量"""
        results = []

        # 1. 格式规范性评估
        format_result = self._evaluate_format(context)
        results.append(format_result)

        # 2. 故障类型准确性评估
        fault_result = self._evaluate_fault_type(context)
        results.append(fault_result)

        # 3. 严重程度评估
        severity_result = self._evaluate_severity(context)
        results.append(severity_result)

        # 4. 建议措施评估
        suggestions_result = self._evaluate_suggestions(context)
        results.append(suggestions_result)

        # 5. 唯一性评估
        uniqueness_result = self._evaluate_uniqueness(context)
        results.append(uniqueness_result)

        total_score = sum(r.score * r.weight for r in results) / sum(r.weight for r in results)

        return {
            "total": total_score,
            "details": {r.name: r.score for r in results},
            "criteria_results": results
        }

    def _evaluate_format(self, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估格式规范性"""
        diag_text = context.diagnosis.diagnosis or ""

        # 正则模式评估
        patterns = [
            {"pattern": r'(probability|概率|confidence|置信度)[：:]\s*\d+%?', "score": 30},
            {"pattern": r'(equipment|device|机组|设备|汽轮机|压缩机)', "score": 40},
            {"pattern": r'(severity|严重程度|等级|level)[：:]\s*(低|中|高|low|medium|high)', "score": 30}
        ]

        result = self.keyword_evaluator.evaluate_regex(diag_text, patterns)
        result.name = "format_compliance"
        result.weight = 0.15
        return result

    def _evaluate_fault_type(self, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估故障类型准确性"""
        predicted = context.diagnosis.predicted_fault
        ground_truth = context.ground_truth.fault_type

        # 使用语义匹配
        match_result = self.semantic_matcher.match(
            " ".join([predicted, ground_truth]),
            ground_truth,
            "industrial"
        )

        if match_result.match_type == "exact":
            score = 100.0
        elif match_result.match_type == "semantic":
            score = 85.0
        elif match_result.match_type == "partial":
            score = 60.0
        else:
            score = 0.0

        return CriterionEvaluationResult(
            name="fault_type_accuracy",
            score=score,
            weight=0.25,
            passed=score >= 60,
            details=f"预测: {predicted}, 真值: {ground_truth}, 类型: {match_result.match_type}",
            method="semantic"
        )

    def _evaluate_severity(self, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估严重程度准确性"""
        predicted = context.diagnosis.predicted_severity
        ground_truth = context.ground_truth.severity

        severity_map = {"低": 1, "中": 2, "高": 3, "low": 1, "medium": 2, "high": 3}
        p_level = severity_map.get(predicted, 0)
        g_level = severity_map.get(ground_truth, 0)

        if p_level == g_level:
            score = 100.0
        elif abs(p_level - g_level) == 1:
            score = 50.0
        else:
            score = 0.0

        return CriterionEvaluationResult(
            name="severity_accuracy",
            score=score,
            weight=0.15,
            passed=p_level == g_level,
            details=f"预测: {predicted}, 真值: {ground_truth}",
            method="exact_match"
        )

    def _evaluate_suggestions(self, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估建议措施质量"""
        suggestions = context.diagnosis.suggestions or ""

        # 检查运行建议
        run_keywords = ["停机", "运行", "监控", "shutdown", "monitor"]
        has_run = any(kw in suggestions for kw in run_keywords)

        # 检查检修建议
        maint_keywords = ["检查", "检修", "更换", "check", "maintenance", "replace"]
        has_maint = any(kw in suggestions for kw in maint_keywords)

        # 检查具体性
        detail_keywords = ["重点", "具体", "应该", "need", "should", "specific"]
        detail_count = sum(1 for kw in detail_keywords if kw in suggestions.lower())

        score = 0
        if has_run:
            score += 40
        if has_maint:
            score += 40
        score += min(detail_count * 5, 20)

        return CriterionEvaluationResult(
            name="suggestions_quality",
            score=float(min(score, 100)),
            weight=0.25,
            passed=score >= 60,
            details=f"运行建议: {'有' if has_run else '无'}, 检修建议: {'有' if has_maint else '无'}",
            method="keyword"
        )

    def _evaluate_uniqueness(self, context: EvaluationContext) -> CriterionEvaluationResult:
        """评估唯一性"""
        diag_text = context.diagnosis.diagnosis or ""
        probability = context.diagnosis.probability

        # 检查明确结论词
        clear_keywords = ["诊断为", "判断为", "确认为", "diagnosed as", "determined as"]
        has_clear = any(kw in diag_text for kw in clear_keywords)

        if probability is None:
            score = 100.0 if has_clear else 50.0
        elif probability >= 0.9:
            score = 100.0
        else:
            score = 70.0

        return CriterionEvaluationResult(
            name="uniqueness",
            score=score,
            weight=0.1,
            passed=score >= 70,
            details=f"概率: {probability}, 明确结论: {'是' if has_clear else '否'}",
            method="rule"
        )


# 评估器工厂
class UniversalEvaluatorFactory:
    """通用评估器工厂"""

    _evaluators = {
        "visual": UniversalFeatureExtractor,
        "analysis": UniversalReasoningEvaluator,
        "diagnosis": UniversalDiagnosisEvaluator,
    }

    @classmethod
    def create_evaluator(cls, dimension: str, config: Optional[Dict[str, Any]] = None) -> BaseUniversalEvaluator:
        """创建评估器

        Args:
            dimension: 维度名称
            config: 配置

        Returns:
            评估器实例
        """
        evaluator_class = cls._evaluators.get(dimension)
        if not evaluator_class:
            raise ValueError(f"未知的评估维度: {dimension}")

        return evaluator_class(config)

    @classmethod
    def create_all_evaluators(cls, config: Optional[Dict[str, Any]] = None) -> Dict[str, BaseUniversalEvaluator]:
        """创建所有评估器

        Args:
            config: 配置

        Returns:
            {维度名称: 评估器}字典
        """
        return {
            dimension: cls.create_evaluator(dimension, config)
            for dimension in cls._evaluators
        }
