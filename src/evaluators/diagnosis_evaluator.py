"""诊断部分评估器 - 通用框架版本

使用通用评估框架进行诊断结论评估，支持:
- 可配置的评估标准（YAML配置）
- 多语言支持（中文、英文、混合语言）
- 语义匹配
- 故障类型标准化
"""

import re
from typing import Dict, Any, Optional
from .base import BaseEvaluator
from ..models.diagnosis import DiagnosisResult
from ..models.case import GroundTruth
from ..models.score import DiagnosisScore


class DiagnosisEvaluator(BaseEvaluator):
    """诊断部分评估器 - 通用框架版本

    评估项:
    1. 结论格式 (format) - 是否符合格式要求
    2. 故障类型 (fault_type) - 故障类型是否正确
    3. 严重程度 (severity) - 严重程度是否正确
    4. 建议措施 (suggestions) - 建议措施是否具体可执行
    5. 唯一性 (uniqueness) - 能定位时是否输出单一结论
    6. 概率合理 (probability) - 双结论时概率是否合理
    """

    # 汽轮机故障类型
    TURBINE_FAULTS = [
        "传感器仪表问题", "支撑轴承磨损", "动静摩擦", "断叶片",
        "转子不平衡", "轴承支撑刚度差", "转子热弯曲", "油膜涡动",
        "汽流扰动", "晃度故障", "联轴器损伤", "轴电流",
        "测温传感器异常", "轴承装配异常", "润滑不良", "轴承漆膜",
        "残余轴向力偏大", "轴位移传感器问题", "零点调校问题"
    ]

    # 压缩机故障类型
    COMPRESSOR_FAULTS = [
        "支撑轴承磨损", "转子渐变不平衡", "叶轮结垢", "动静摩擦",
        "对中不良", "联轴器损伤", "气流扰动", "旋转失速",
        "喘振", "气体激振", "轴电流", "突发性不平衡",
        "传感器故障", "支撑轴承刚度差异"
    ]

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

        # 初始化通用评估器
        if self.use_universal:
            self._init_universal_evaluator()

    def _init_universal_evaluator(self):
        """初始化通用评估器"""
        try:
            from .universal import ConfigManager
            from .universal.semantic_matcher import SemanticMatcher, MultilingualTextProcessor

            # 创建语义匹配器
            self.semantic_matcher = SemanticMatcher()
            self.text_processor = MultilingualTextProcessor()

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

    def evaluate(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> DiagnosisScore:
        """评估诊断部分

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            DiagnosisScore: 诊断评分
        """
        if self.use_universal and self.universal_available:
            return self._evaluate_with_universal(diagnosis, ground_truth)
        else:
            return self._evaluate_with_traditional(diagnosis, ground_truth)

    def _evaluate_with_universal(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> DiagnosisScore:
        """使用通用框架评估"""
        score = DiagnosisScore()

        diag_text = diagnosis.diagnosis
        suggestions = diagnosis.suggestions

        # 1. 结论格式检查
        score.format = self._check_format_universal(diag_text)

        # 2. 故障类型检查（使用语义匹配）
        score.fault_type = self._check_fault_type_universal(diagnosis.predicted_fault, ground_truth.fault_type)

        # 3. 严重程度检查
        score.severity = self._check_severity(diagnosis.predicted_severity, ground_truth.severity)

        # 4. 建议措施检查（支持多语言）
        score.suggestions = self._check_suggestions_universal(suggestions)

        # 5. 唯一性检查
        score.uniqueness = self._check_uniqueness(diag_text, diagnosis.probability)

        # 6. 概率合理性检查
        score.probability = self._check_probability(diagnosis.probability)

        # 计算总分
        weights = self.config.get("diagnosis_weights", {})
        score.calculate_total(weights)

        return score

    def _check_format_universal(self, diagnosis_text: str) -> float:
        """检查结论格式（支持多语言）"""
        if not diagnosis_text:
            return 0.0

        score = 0

        # 多语言概率模式
        probability_patterns = [
            r'(probability|概率|confidence|置信度|概率)[：:]\s*\d+%',
            r'(probability|confidence)\s*:\s*\d+%'
        ]
        for pattern in probability_patterns:
            if re.search(pattern, diagnosis_text):
                score += 30
                break

        # 多语言设备模式
        equipment_patterns = [
            r'(机组|设备|汽轮机|压缩机|turbine|compressor|equipment|unit)'
        ]
        for pattern in equipment_patterns:
            if re.search(pattern, diagnosis_text):
                score += 40
                break

        # 多语言严重程度模式
        severity_patterns = [
            r'(severity|严重程度|等级|level|grade)[：:]\s*(低|中|高|low|medium|high)',
            r'(severity|level)\s*:\s*(low|medium|high)'
        ]
        for pattern in severity_patterns:
            if re.search(pattern, diagnosis_text):
                score += 30
                break

        return float(score)

    def _check_fault_type_universal(self, predicted: str, ground_truth: str) -> float:
        """检查故障类型（使用通用语义匹配）"""
        if not predicted:
            return 0.0

        # 如果启用了语义匹配
        if self.enable_semantic_match and hasattr(self, 'semantic_matcher'):
            match_result = self.semantic_matcher.match(
                " ".join([predicted, ground_truth]),
                ground_truth,
                domain="industrial"
            )

            # 根据匹配类型返回分数
            if match_result.match_type == "exact":
                return 100.0
            elif match_result.match_type == "semantic":
                return 85.0
            elif match_result.match_type == "partial":
                return 60.0
            else:
                return 0.0

        # 回退到传统方法
        return self._check_fault_type_traditional(predicted, ground_truth)

    def _check_fault_type_traditional(self, predicted: str, ground_truth: str) -> float:
        """检查故障类型（传统方法）"""
        # 标准化故障类型以支持语义匹配
        predicted_normalized = self._normalize_fault_type(predicted)
        ground_normalized = self._normalize_fault_type(ground_truth)

        # 精确匹配（标准化后）
        if predicted_normalized == ground_normalized:
            return 100.0

        # 精确匹配（原始字符串）
        if predicted == ground_truth:
            return 100.0

        # 包含匹配（标准化后）
        if ground_normalized in predicted_normalized or predicted_normalized in ground_normalized:
            return 85.0

        # 包含匹配（原始字符串）
        if ground_truth in predicted or predicted in ground_truth:
            return 80.0

        # 关键词匹配
        predicted_words = set(predicted.split())
        gt_words = set(ground_truth.split())
        overlap = predicted_words & gt_words

        if overlap:
            return min(len(overlap) / max(len(gt_words), 1) * 100, 60)

        # 检查是否在知识库中
        all_faults = self.TURBINE_FAULTS + self.COMPRESSOR_FAULTS
        if predicted in all_faults:
            return 20.0

        return 0.0

    def _check_suggestions_universal(self, suggestions: str) -> float:
        """检查建议措施（支持多语言）"""
        if not suggestions:
            return 0.0

        # 多语言运行建议关键词
        run_keywords_map = {
            "zh": ["停机", "运行", "监控"],
            "en": ["shutdown", "operation", "monitor", "stop"]
        }

        # 多语言检修建议关键词
        maint_keywords_map = {
            "zh": ["检查", "检修", "更换"],
            "en": ["check", "maintenance", "replace", "inspect"]
        }

        # 多语言具体性指示词
        detail_keywords_map = {
            "zh": ["重点", "具体", "应该", "需要"],
            "en": ["key", "specific", "should", "need"]
        }

        # 检测语言
        suggestions_lower = suggestions.lower()
        language = "zh"  # 默认中文
        if any(word in suggestions_lower for words in run_keywords_map["en"] for word in words):
            language = "en"

        run_keywords = run_keywords_map.get(language, run_keywords_map["zh"])
        maint_keywords = maint_keywords_map.get(language, maint_keywords_map["zh"])
        detail_keywords = detail_keywords_map.get(language, detail_keywords_map["zh"])

        has_run = any(kw in suggestions_lower for kw in run_keywords)
        has_maint = any(kw in suggestions_lower for kw in maint_keywords)
        detail_count = sum(1 for kw in detail_keywords if kw in suggestions_lower)

        score = 0
        if has_run:
            score += 40
        if has_maint:
            score += 40
        score += min(detail_count * 5, 20)

        return float(min(score, 100))

    def _evaluate_with_traditional(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> DiagnosisScore:
        """使用传统方法评估（向后兼容）"""
        score = DiagnosisScore()

        diag_text = diagnosis.diagnosis
        suggestions = diagnosis.suggestions

        # 1. 结论格式检查
        score.format = self._check_format(diag_text)

        # 2. 故障类型检查
        score.fault_type = self._check_fault_type(diagnosis.predicted_fault, ground_truth.fault_type)

        # 3. 严重程度检查
        score.severity = self._check_severity(diagnosis.predicted_severity, ground_truth.severity)

        # 4. 建议措施检查
        score.suggestions = self._check_suggestions(suggestions)

        # 5. 唯一性检查
        score.uniqueness = self._check_uniqueness(diag_text, diagnosis.probability)

        # 6. 概率合理性检查
        score.probability = self._check_probability(diagnosis.probability)

        # 计算总分
        weights = self.config.get("diagnosis_weights", {})
        score.calculate_total(weights)

        return score

    # ===== 传统评估方法（向后兼容） =====

    def _check_format(self, diagnosis_text: str) -> float:
        """检查结论格式"""
        if not diagnosis_text:
            return 0.0

        has_probability = bool(re.search(r'\d+%', diagnosis_text))
        has_structure = bool(
            re.search(r'(机组|设备|汽轮机|压缩机)', diagnosis_text) and
            re.search(r'(故障|问题|异常)', diagnosis_text)
        )
        has_severity = bool(re.search(r'严重程度[：:]\s*[低中高]', diagnosis_text))

        score = 0
        if has_probability:
            score += 30
        if has_structure:
            score += 40
        if has_severity:
            score += 30

        return float(score)

    def _check_fault_type(self, predicted: str, ground_truth: str) -> float:
        """检查故障类型（支持语义匹配）"""
        return self._check_fault_type_traditional(predicted, ground_truth)

    def _normalize_fault_type(self, fault: str) -> str:
        """标准化故障类型以支持语义匹配

        将各种表达方式映射到标准术语
        """
        import re

        fault_without_suffix = fault.replace('故障', '').strip()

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

        if fault_without_suffix in normalizations:
            return normalizations[fault_without_suffix]

        for key, value in normalizations.items():
            if key in fault_without_suffix or fault_without_suffix in key:
                return value

        return fault_without_suffix

    def _check_severity(self, predicted: str, ground_truth: str) -> float:
        """检查严重程度"""
        if not predicted:
            return 0.0

        severity_map = {"低": 1, "中": 2, "高": 3, "low": 1, "medium": 2, "high": 3}
        p_level = severity_map.get(predicted, 0)
        g_level = severity_map.get(ground_truth, 0)

        if p_level == 0:
            return 0.0

        if p_level == g_level:
            return 100.0

        if abs(p_level - g_level) == 1:
            return 50.0

        return 0.0

    def _check_suggestions(self, suggestions: str) -> float:
        """检查建议措施"""
        if not suggestions:
            return 0.0

        has_run_suggestion = any(
            kw in suggestions for kw in
            ["停机", "运行", "监控", "调整", "注意", "避免"]
        )

        has_maint_suggestion = any(
            kw in suggestions for kw in
            ["检查", "检修", "更换", "调整", "维修", "处理"]
        )

        detail_indicators = ["重点", "具体", "建议", "应该", "需要"]
        detail_count = sum(1 for ind in detail_indicators if ind in suggestions)

        score = 0
        if has_run_suggestion:
            score += 40
        if has_maint_suggestion:
            score += 40

        score += min(detail_count * 5, 20)

        return float(min(score, 100))

    def _check_uniqueness(self, diagnosis_text: str, probability: float) -> float:
        """检查唯一性"""
        if not diagnosis_text:
            return 0.0

        if probability is None:
            has_clear_conclusion = any(
                kw in diagnosis_text for kw in
                ["诊断为", "判断为", "确认为", "属于", "diagnosed as", "determined as"]
            )
            return 100.0 if has_clear_conclusion else 50.0

        if probability >= 0.9:
            return 100.0

        return 70.0

    def _check_probability(self, probability: float) -> float:
        """检查概率合理性"""
        if probability is None:
            return 100.0

        if 0 <= probability <= 1:
            if probability >= 0.9 or probability <= 0.1:
                return 90.0
            elif 0.4 <= probability <= 0.6:
                return 100.0
            else:
                return 80.0

        return 0.0
