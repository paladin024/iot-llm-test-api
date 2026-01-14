"""准确性评估器（PRF计算）- 通用框架版本

使用通用评估框架进行准确性评估，支持:
- 可配置的评估标准
- 语义匹配
- 多结论支持
"""

from typing import List, Dict, Any, Tuple, Optional
from .base import BaseEvaluator
from ..models.diagnosis import DiagnosisResult
from ..models.case import GroundTruth
from ..models.score import AccuracyScore
from ..models.evaluation import CaseDetail


class AccuracyEvaluator(BaseEvaluator):
    """准确性评估器 - 通用框架版本

    计算混淆矩阵和PRF指标（Precision, Recall, F1-Score）
    """

    def __init__(self, config: Dict[str, Any] = None):
        """初始化评估器

        Args:
            config: 配置字典，可包含:
                - use_universal: bool, 是否使用通用框架（默认True）
                - universal_config_path: str, 通用框架配置文件路径
                - enable_semantic_match: bool, 是否启用语义匹配（默认True）
        """
        super().__init__(config)
        self.use_universal = self.config.get("use_universal", True)
        self.universal_config_path = self.config.get("universal_config_path", None)
        self.enable_semantic_match = self.config.get("enable_semantic_match", True)

        self.case_details: List[CaseDetail] = []

        # 初始化通用评估器
        if self.use_universal:
            self._init_universal_evaluator()

    def _init_universal_evaluator(self):
        """初始化通用评估器"""
        try:
            from .universal import ConfigManager
            from .universal.semantic_matcher import SemanticMatcher

            # 创建语义匹配器
            self.semantic_matcher = SemanticMatcher()

            # 加载配置
            if self.universal_config_path:
                config_manager = ConfigManager()
                self.profile = config_manager.load_profile(self.universal_config_path)
            else:
                config_manager = ConfigManager()
                self.profile = config_manager.load_default_profile()

            self.universal_available = True
        except ImportError as e:
            self.universal_available = False
            import warnings
            warnings.warn(f"通用评估框架不可用，将使用传统评估方法: {e}")

    def evaluate(self, diagnosis=None, ground_truth=None):
        """评估单个诊断的准确性（实现抽象方法）"""
        if diagnosis and ground_truth:
            return self.evaluate_single(diagnosis, ground_truth)
        # 批量评估使用evaluate_batch
        return None

    def evaluate_batch(self, diagnoses: List[DiagnosisResult], ground_truths: List[GroundTruth]) -> AccuracyScore:
        """批量评估准确性（计算PRF）

        Args:
            diagnoses: 诊断结果列表
            ground_truths: 真值标注列表

        Returns:
            准确性评分
        """
        score = AccuracyScore()
        score.total_count = len(diagnoses)

        # 计算混淆矩阵
        tp, fp, fn = self._calculate_confusion_matrix(diagnoses, ground_truths)

        # 计算指标
        score.calculate_from_confusion_matrix(tp, fp, fn)

        return score

    def evaluate_single(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> CaseDetail:
        """评估单个案例的准确性

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            案例详情
        """
        detail = CaseDetail(case_id=diagnosis.case_id)

        # 检查故障类型是否正确
        detail.is_correct = self._is_correct(diagnosis, ground_truth)
        detail.predicted_fault = diagnosis.predicted_fault
        detail.ground_truth_fault = ground_truth.fault_type

        if not detail.is_correct:
            detail.error_message = self._analyze_error(diagnosis, ground_truth)

        self.case_details.append(detail)
        return detail

    def _calculate_confusion_matrix(self, diagnoses: List[DiagnosisResult],
                                   ground_truths: List[GroundTruth]) -> Tuple[int, int, int]:
        """计算混淆矩阵

        Returns:
            (TP, FP, FN)
            - TP: 故障类型和严重程度都正确
            - FP: 故障类型或严重程度错误
            - FN: 未诊断出实际存在的故障
        """
        tp = fp = fn = 0

        for diagnosis, ground_truth in zip(diagnoses, ground_truths):
            if self._is_correct(diagnosis, ground_truth):
                tp += 1
            else:
                # 区分FP和FN
                if diagnosis.predicted_fault:
                    fp += 1
                else:
                    fn += 1

        return tp, fp, fn

    def _is_correct(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> bool:
        """判断诊断是否正确

        判断标准:
        - 故障类型必须完全匹配或包含匹配
        - 严重程度允许相差1级
        - 支持语义同义词匹配
        - 支持多结论：只要有任何一个结论正确即可

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            是否正确
        """
        # 优先检查所有结论（支持多结论匹配）
        if diagnosis.conclusions:
            for conclusion in diagnosis.conclusions:
                if self._check_single_conclusion(conclusion.fault_type, conclusion.severity, ground_truth):
                    return True
            # 所有结论都不正确
            return False

        # 兼容旧代码：如果没有 conclusions，检查 predicted_fault
        if not diagnosis.predicted_fault:
            return False

        return self._check_single_conclusion(diagnosis.predicted_fault, diagnosis.predicted_severity, ground_truth)

    def _check_single_conclusion(self, fault_type: str, severity: str, ground_truth: GroundTruth) -> bool:
        """检查单个结论是否正确

        Args:
            fault_type: 故障类型
            severity: 严重程度
            ground_truth: 真值标注

        Returns:
            是否正确
        """
        # 检查故障类型
        if not fault_type:
            return False

        # 使用语义匹配或传统方法
        fault_match = False
        if self.enable_semantic_match and self.use_universal and hasattr(self, 'semantic_matcher'):
            # 使用语义匹配器
            match_result = self.semantic_matcher.match(
                " ".join([fault_type, ground_truth.fault_type]),
                ground_truth.fault_type,
                domain="industrial"
            )
            fault_match = match_result.matched
        else:
            # 传统方法
            fault_match = self._check_fault_type_traditional(fault_type, ground_truth.fault_type)

        if not fault_match:
            return False

        # 检查严重程度（允许相差1级）
        severity_map = {"低": 1, "中": 2, "高": 3, "low": 1, "medium": 2, "high": 3}
        p_level = severity_map.get(severity, 0)
        g_level = severity_map.get(ground_truth.severity, 0)

        if p_level == 0:
            return False

        severity_match = abs(p_level - g_level) <= 1

        return fault_match and severity_match

    def _check_fault_type_traditional(self, fault_type: str, ground_truth: str) -> bool:
        """传统方法检查故障类型（向后兼容）

        Args:
            fault_type: 预测的故障类型
            ground_truth: 真实的故障类型

        Returns:
            是否匹配
        """
        # 标准化故障类型以支持语义匹配
        predicted_normalized = self._normalize_fault_type(fault_type)
        ground_normalized = self._normalize_fault_type(ground_truth)

        # 精确匹配或包含匹配
        fault_match = (
            fault_type == ground_truth or
            ground_truth in fault_type or
            fault_type in ground_truth or
            predicted_normalized == ground_normalized or
            ground_normalized in predicted_normalized
        )

        return fault_match

    def _normalize_fault_type(self, fault: str) -> str:
        """标准化故障类型以支持语义匹配

        将各种表达方式映射到标准术语

        Args:
            fault: 故障类型字符串

        Returns:
            标准化后的故障类型
        """
        import re

        # 移除"故障"后缀进行标准化
        fault_without_suffix = fault.replace('故障', '').strip()

        # 标准化映射表（与DiagnosisEvaluator保持一致）
        normalizations = {
            # 断叶片相关
            '断叶片': '断叶片',
            'blade break': '断叶片',
            'blade fracture': '断叶片',
            '叶片断裂': '断叶片',
            '叶片损伤': '断叶片',
            '叶片损伤断裂': '断叶片',
            '转子叶片损伤断裂': '断叶片',
            '转子叶片断裂': '断叶片',

            # 不平衡相关
            '转子不平衡': '不平衡',
            '质量不平衡': '不平衡',
            'imbalance': '不平衡',
            'unbalance': '不平衡',
            'mass imbalance': '不平衡',
            '突发性不平衡': '不平衡',
            '突发不平衡': '不平衡',
            '渐变不平衡': '不平衡',

            # 汽封摩擦相关
            '汽封摩擦': '摩擦',
            '动静摩擦': '摩擦',
            '径向摩擦': '摩擦',
            '动静碰摩': '摩擦',
            '碰摩': '摩擦',
            'rub': '摩擦',
            'friction': '摩擦',
            '摩擦': '摩擦',

            # 转子弯曲相关
            '轴弯曲': '弯曲',
            '转子弯曲': '弯曲',
            '转子热弯曲': '弯曲',
            '热弯曲': '弯曲',
            'bend': '弯曲',
            'bow': '弯曲',

            # 临界响应相关
            '临界响应大': '临界响应大',
            '临界转速响应大': '临界响应大',
            '临界响应': '临界响应大',
            '临界转速响应': '临界响应大',
            '过临界': '临界响应大',
            '临界': '临界响应大',

            # 喘振相关
            '喘振': '喘振',
            'surge': '喘振',
            '旋转失速': '喘振',
            'stall': '喘振',

            # 油膜振荡相关
            '油膜振荡': '油膜振荡',
            'oil whirl': '油膜振荡',
            'oil whip': '油膜振荡',
            '油膜涡动': '油膜振荡',

            # 不对中相关
            '不对中': '不对中',
            'misalignment': '不对中',
            '转子不对中': '不对中',
            '对中不良': '不对中',
            '对中偏差': '不对中',

            # 轴向位移相关
            '轴向位移': '轴向位移',
            '轴向位移大': '轴向位移',
            'axial displacement': '轴向位移',

            # 气流压力脉动相关
            '气流压力脉动': '气流压力脉动',
            '压力脉动': '气流压力脉动',
            '气流脉动': '气流压力脉动',

            # 密封环磨损相关
            '密封环磨损': '密封环磨损',
            'seal wear': '密封环磨损',
            '密封磨损': '密封环磨损',

            # 气体激振相关
            '气体激振': '气体激振',
            '气流激振': '气体激振',
            'gas excitation': '气体激振',
        }

        # 尝试精确匹配
        if fault_without_suffix in normalizations:
            return normalizations[fault_without_suffix]

        # 尝试部分匹配
        for key, value in normalizations.items():
            if key in fault_without_suffix or fault_without_suffix in key:
                return value

        # 如果没有匹配，返回原值（移除"故障"后缀）
        return fault_without_suffix

    def _analyze_error(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> str:
        """分析错误原因

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            错误信息描述
        """
        errors = []

        if not diagnosis.predicted_fault:
            errors.append("未诊断出故障")
        elif diagnosis.predicted_fault != ground_truth.fault_type:
            errors.append(f"故障类型错误: 预测'{diagnosis.predicted_fault}', 实际'{ground_truth.fault_type}'")

        if diagnosis.predicted_severity != ground_truth.severity:
            severity_map = {"低": 1, "中": 2, "高": 3}
            p_level = severity_map.get(diagnosis.predicted_severity, 0)
            g_level = severity_map.get(ground_truth.severity, 0)
            if abs(p_level - g_level) > 1:
                errors.append(f"严重程度错误: 预测'{diagnosis.predicted_severity}', 实际'{ground_truth.severity}'")

        return "; ".join(errors) if errors else "诊断错误"

