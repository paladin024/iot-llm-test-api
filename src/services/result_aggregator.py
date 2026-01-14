"""结果汇总服务 - 使用投票法汇总多次诊断结果"""

from typing import List
from collections import Counter
from ..models.diagnosis import DiagnosisResult
import logging

logger = logging.getLogger(__name__)


class ResultAggregator:
    """多次诊断结果汇总器 - 使用投票法汇总"""

    def aggregate(self, results: List[DiagnosisResult]) -> DiagnosisResult:
        """
        使用投票法汇总多个诊断结果

        Args:
            results: 多次调用的DiagnosisResult列表

        Returns:
            汇总后的DiagnosisResult（包含原始结果信息）
        """
        if not results:
            return None

        if len(results) == 1:
            # 只有一个结果，设置基本信息后返回
            results[0].repeat_calls = 1
            results[0].raw_results = [results[0].raw_output]
            results[0].consistency_score = 1.0
            return results[0]

        # 保存原始结果（用于报告展示）
        raw_outputs = [r.raw_output for r in results]
        all_conclusions = [r.conclusions for r in results]

        # 使用投票法汇总 - 获取投票胜出的结果
        aggregated = self._aggregate_by_majority(results)

        # 直接在聚合结果上设置多次调用信息
        # 注意：aggregated 是从 results 中选择的已解析对象，保留了所有解析信息
        aggregated.repeat_calls = len(results)
        aggregated.raw_results = raw_outputs
        aggregated.consistency_score = self._calculate_consistency(all_conclusions)

        logger.info(f"汇总 {len(results)} 个诊断结果，一致性分数: {aggregated.consistency_score:.2f}")
        logger.debug(f"  汇总后 graph_features 长度: {len(aggregated.graph_features)}")
        logger.debug(f"  汇总后 causal_reasoning 长度: {len(aggregated.causal_reasoning)}")

        return aggregated

    def _aggregate_by_majority(self, results: List[DiagnosisResult]) -> DiagnosisResult:
        """投票法：选择出现最多的故障类型

        优先选择包含完整 graph_features 和 causal_reasoning 的结果
        """
        # 统计故障类型
        fault_types = []
        for r in results:
            if r.conclusions and r.conclusions[0] and r.conclusions[0].fault_type:
                fault_types.append(r.conclusions[0].fault_type)
            elif r.predicted_fault:
                # 如果没有conclusions，使用predicted_fault
                fault_types.append(r.predicted_fault)

        if fault_types:
            # 统计出现最多的故障类型
            most_common = Counter(fault_types).most_common(1)[0][0]
            logger.info(f"投票结果: {most_common} (出现 {Counter(fault_types)[most_common]}/{len(fault_types)} 次)")

            # 优先选择包含完整字段的结果
            # 首先筛选出包含 graph_features 和 causal_reasoning 的结果
            complete_results = []
            incomplete_results = []

            for r in results:
                is_complete = len(r.graph_features) > 0 and len(r.causal_reasoning) > 0
                has_matching_fault = (
                    (r.conclusions and r.conclusions[0] and r.conclusions[0].fault_type == most_common) or
                    r.predicted_fault == most_common
                )

                if has_matching_fault:
                    if is_complete:
                        complete_results.append(r)
                    else:
                        incomplete_results.append(r)

            # 优先返回完整的结果
            if complete_results:
                logger.info(f"  选择包含完整字段的结果 (graph_features={len(complete_results[0].graph_features)}, causal_reasoning={len(complete_results[0].causal_reasoning)})")
                return complete_results[0]
            elif incomplete_results:
                logger.warning(f"  警告：所有匹配结果都不完整 (graph_features={len(incomplete_results[0].graph_features)}, causal_reasoning={len(incomplete_results[0].causal_reasoning)})")
                return incomplete_results[0]

        # 如果没有有效的故障类型，返回第一个结果
        logger.warning(f"  警告：无法找到匹配的故障类型，返回第一个结果")
        return results[0]

    def _calculate_consistency(self, all_conclusions: List[List]) -> float:
        """计算多次调用的一致性分数 (0-1)"""
        # 过滤有效的结论（非空且包含故障类型）
        valid_conclusions = []
        for c in all_conclusions:
            if c and c[0] and c[0].fault_type:
                valid_conclusions.append(c)

        if len(valid_conclusions) < 2:
            return 1.0

        # 获取主要结论
        primary_faults = [c[0].fault_type for c in valid_conclusions]

        # 计算相同结论的比例
        most_common_count = Counter(primary_faults).most_common(1)[0][1]
        consistency = most_common_count / len(primary_faults)

        logger.info(f"一致性计算: {most_common_count}/{len(primary_faults)} = {consistency:.2f}")

        return consistency
