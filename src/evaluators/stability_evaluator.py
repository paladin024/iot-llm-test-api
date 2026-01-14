"""稳定性评估器 - 评估多次调用结果的一致性

使用通用评估框架进行稳定性评估，支持:
- 可配置的权重
- 细化的评估标准
- 结论一致性评估
- 结果可重复性评估（细分为多个子项）
"""

import logging
from typing import Dict, Any, Optional, List
from collections import Counter
from .base import BaseEvaluator
from ..models.score import StabilityScore


logger = logging.getLogger(__name__)


class StabilityEvaluator(BaseEvaluator):
    """稳定性评估器 - 评估多次调用结果的一致性

    评估项:
    1. 结论一致性 (consistency) - 多次调用主要结论的一致程度
    2. 结果可重复性 (reproducibility) - 细分为多个子项:
       - 输出结构稳定性 (structure_stability) - 输出格式的一致性
       - 关键字段完整性 (field_completeness) - 关键字段的完整性
       - 数值稳定性 (value_stability) - 概率、严重程度等数值的一致性
       - 内容相似度 (content_similarity) - graph_features、reasoning等内容相似度
    """

    def __init__(self, config: Dict[str, Any] = None):
        """初始化评估器

        Args:
            config: 配置字典，可包含:
                - stability_weights: dict, 权重配置
                    - consistency: float, 结论一致性权重（默认0.4）
                    - structure_stability: float, 结构稳定性权重（默认0.15）
                    - field_completeness: float, 字段完整性权重（默认0.15）
                    - value_stability: float, 数值稳定性权重（默认0.15）
                    - content_similarity: float, 内容相似度权重（默认0.15）
        """
        super().__init__(config)
        self.weights = config.get("stability_weights", {}) if config else {}

    def evaluate(self, diagnosis, ground_truth) -> StabilityScore:
        """
        评估诊断结果的稳定性

        Args:
            diagnosis: DiagnosisResult对象（包含raw_results和consistency_score）
            ground_truth: GroundTruth对象（本评估器不使用）

        Returns:
            StabilityScore对象
        """
        score = StabilityScore()

        # 如果只有一次调用，稳定性得分为满分
        if diagnosis.repeat_calls <= 1:
            score.consistency = 100.0
            score.reproducibility = 100.0
            score.calculate_total(self.weights)
            logger.info(f"稳定性评估: 单次调用，默认满分")
            return score

        # 1. 结论一致性评估
        score.consistency = self._evaluate_consistency(diagnosis)
        logger.info(f"  结论一致性: {score.consistency:.2f}")

        # 2. 结果可重复性评估（细化）
        reproducibility_breakdown = self._evaluate_reproducibility_detailed(diagnosis)
        score.reproducibility = reproducibility_breakdown["total"]
        logger.info(f"  结果可重复性: {score.reproducibility:.2f} (结构:{reproducibility_breakdown['structure_stability']:.2f}, 字段:{reproducibility_breakdown['field_completeness']:.2f}, 数值:{reproducibility_breakdown['value_stability']:.2f}, 内容:{reproducibility_breakdown['content_similarity']:.2f})")

        # 计算总分
        score.calculate_total(self.weights)
        return score

    def _evaluate_consistency(self, diagnosis) -> float:
        """
        评估多次调用的结论一致性

        评分标准：
        - 所有调用结论完全一致：100分
        - 大部分一致（>=75%）：80-99分
        - 部分一致（>=50%）：60-79分
        - 少数一致（<50%）：0-59分

        Args:
            diagnosis: 包含raw_results和consistency_score的诊断结果

        Returns:
            一致性分数 (0-100)
        """
        if not diagnosis.raw_results or len(diagnosis.raw_results) <= 1:
            return 100.0

        # 使用已计算的一致性分数
        consistency_ratio = diagnosis.consistency_score

        # 转换为百分制
        if consistency_ratio >= 1.0:
            return 100.0
        elif consistency_ratio >= 0.75:
            return 80.0 + (consistency_ratio - 0.75) * 80.0  # 80-99分
        elif consistency_ratio >= 0.50:
            return 60.0 + (consistency_ratio - 0.50) * 80.0  # 60-79分
        else:
            return consistency_ratio * 100.0  # 0-59分

    def _evaluate_reproducibility_detailed(self, diagnosis) -> Dict[str, float]:
        """
        细化评估结果的可重复性

        Args:
            diagnosis: 包含raw_results的诊断结果

        Returns:
            包含各子项分数的字典
        """
        if not diagnosis.raw_results or len(diagnosis.raw_results) <= 1:
            return {
                "structure_stability": 100.0,
                "field_completeness": 100.0,
                "value_stability": 100.0,
                "content_similarity": 100.0,
                "total": 100.0
            }

        # 解析所有原始结果
        from ..models.diagnosis import DiagnosisResult
        parsed_results = []
        for raw in diagnosis.raw_results:
            temp = DiagnosisResult(diagnosis.model, diagnosis.case_id, raw)
            if temp.parse_output():
                parsed_results.append(temp)
            else:
                # 解析失败，也算一个结果（表示格式不稳定）
                parsed_results.append(temp)

        if len(parsed_results) < 2:
            return {
                "structure_stability": 0.0,
                "field_completeness": 0.0,
                "value_stability": 0.0,
                "content_similarity": 0.0,
                "total": 0.0
            }

        # 细化评估项
        structure_score = self._check_structure_stability(parsed_results)
        field_score = self._check_field_completeness_detailed(parsed_results)
        value_score = self._check_value_stability(parsed_results)
        content_score = self._check_content_similarity(parsed_results)

        # 加权计算总分
        w = self.weights.get("structure_stability", 0.25)
        w += self.weights.get("field_completeness", 0.25)
        w += self.weights.get("value_stability", 0.25)
        w += self.weights.get("content_similarity", 0.25)

        if w > 0:
            total = (
                structure_score * self.weights.get("structure_stability", 0.25) +
                field_score * self.weights.get("field_completeness", 0.25) +
                value_score * self.weights.get("value_stability", 0.25) +
                content_score * self.weights.get("content_similarity", 0.25)
            ) / w
        else:
            total = (structure_score + field_score + value_score + content_score) / 4

        return {
            "structure_stability": structure_score,
            "field_completeness": field_score,
            "value_stability": value_score,
            "content_similarity": content_score,
            "total": total
        }

    def _check_structure_stability(self, results: List) -> float:
        """检查输出结构稳定性

        评估标准：
        - 所有结果都成功解析为结构化数据：100分
        - 部分成功解析：按比例计分
        - 所有都解析失败：0分

        Args:
            results: 解析后的诊断结果列表

        Returns:
            结构稳定性分数 (0-100)
        """
        # 检查是否有conclusions（表示成功解析为JSON）
        has_conclusions = sum(1 for r in results if r.conclusions and len(r.conclusions) > 0)
        return (has_conclusions / len(results)) * 100.0

    def _check_field_completeness_detailed(self, results: List) -> float:
        """检查关键字段完整性（细化版本）

        评估标准：
        - 检查每个结果的关键字段（fault_type, severity, probability, equipment）
        - 计算字段完整度

        Args:
            results: 解析后的诊断结果列表

        Returns:
            字段完整性分数 (0-100)
        """
        valid_results = [r for r in results if r.conclusions and len(r.conclusions) > 0]

        if not valid_results:
            return 0.0

        # 检查每个结论的字段完整性
        total_fields = 0
        complete_fields = 0

        for r in valid_results:
            for c in r.conclusions:
                total_fields += 4  # fault_type, severity, probability, equipment
                if c.fault_type:
                    complete_fields += 1
                if c.severity:
                    complete_fields += 1
                if c.probability > 0:
                    complete_fields += 1
                if c.equipment:
                    complete_fields += 1

        return (complete_fields / total_fields) * 100.0 if total_fields > 0 else 0.0

    def _check_value_stability(self, results: List) -> float:
        """检查数值稳定性

        评估标准：
        - 严重程度的一致性
        - 概率分布的合理性

        Args:
            results: 解析后的诊断结果列表

        Returns:
            数值稳定性分数 (0-100)
        """
        valid_results = [r for r in results if r.conclusions and len(r.conclusions) > 0]

        if not valid_results:
            return 0.0

        # 1. 检查严重程度一致性
        severities = [c.severity for r in valid_results for c in r.conclusions if c.severity]
        severity_score = 0.0
        if severities:
            # 统计最严重的严重程度
            most_common_count = Counter(severities).most_common(1)[0][1]
            severity_score = (most_common_count / len(severities)) * 100.0

        # 2. 检查概率分布合理性
        probabilities = [c.probability for r in valid_results for c in r.conclusions if c.probability > 0]
        probability_score = 100.0  # 默认给满分
        if len(probabilities) >= 2:
            # 检查主要结论的概率是否稳定（>=80%或<=20%表示明确）
            high_conf_count = sum(1 for p in probabilities if p >= 80 or p <= 20)
            probability_score = (high_conf_count / len(probabilities)) * 100.0

        # 平均分数
        return (severity_score + probability_score) / 2

    def _check_content_similarity(self, results: List) -> float:
        """检查内容相似度

        评估标准：
        - graph_features的相似度（基于关键词重叠）
        - causal_reasoning的相似度（基于关键词重叠）

        Args:
            results: 解析后的诊断结果列表

        Returns:
            内容相似度分数 (0-100)
        """
        # 提取graph_features
        features_list = [r.graph_features for r in results if r.graph_features]
        # 提取causal_reasoning
        reasoning_list = [r.causal_reasoning for r in results if r.causal_reasoning]

        # 计算相似度
        similarity_scores = []

        if len(features_list) >= 2:
            features_sim = self._calculate_text_similarity(features_list)
            similarity_scores.append(features_sim)

        if len(reasoning_list) >= 2:
            reasoning_sim = self._calculate_text_similarity(reasoning_list)
            similarity_scores.append(reasoning_sim)

        if similarity_scores:
            return sum(similarity_scores) / len(similarity_scores)
        else:
            return 50.0  # 默认中等分数

    def _calculate_text_similarity(self, texts: List[str]) -> float:
        """计算文本相似度（基于关键词和字符重叠）

        Args:
            texts: 文本列表

        Returns:
            相似度分数 (0-100)
        """
        if not texts or len(texts) < 2:
            return 0.0

        # 提取关键词（按空格和标点分词）
        word_sets = []
        for text in texts:
            # 简单分词：按空格和常见标点分割
            import re
            words = re.findall(r'[\w]+', text.lower())
            word_sets.append(set(words))

        # 计算两两相似度
        similarities = []
        for i in range(len(word_sets)):
            for j in range(i + 1, len(word_sets)):
                set1, set2 = word_sets[i], word_sets[j]
                if set1 or set2:
                    # Jaccard相似度
                    intersection = len(set1 & set2)
                    union = len(set1 | set2)
                    sim = intersection / union if union > 0 else 0
                    similarities.append(sim)

        if similarities:
            avg_sim = sum(similarities) / len(similarities)
            return avg_sim * 100.0

        return 0.0
