"""视觉部分评估器 - 通用框架版本

使用通用评估框架进行视觉特征提取评估，支持:
- 可配置的评估标准（YAML配置）
- 多语言支持（中文、英文、混合语言）
- 可选的LLM辅助评估
- 语义匹配
"""

from typing import Dict, Any, Optional
from .base import BaseEvaluator
from ..models.diagnosis import DiagnosisResult
from ..models.case import GroundTruth
from ..models.score import VisualScore


class VisualEvaluator(BaseEvaluator):
    """视觉部分评估器 - 通用框架版本

    评估项:
    1. 特征完整性 (completeness) - 是否提取了所有关键视觉特征
    2. 特征准确性 (accuracy) - 提取的特征数值、单位是否准确
    3. 特征详细度 (detail) - 特征描述是否细致入微
    4. 图谱引用 (reference) - 是否正确标记图片名称
    5. 无臆造 (no_fabrication) - 是否仅基于真实图谱特征
    """

    def __init__(self, config: Dict[str, Any] = None):
        """初始化评估器

        Args:
            config: 配置字典，可包含:
                - use_universal: bool, 是否使用通用框架（默认True）
                - universal_config_path: str, 通用框架配置文件路径
                - enable_llm: bool, 是否启用LLM评估
                - llm_model: str, LLM模型名称
        """
        super().__init__(config)
        self.use_universal = self.config.get("use_universal", True)
        self.universal_config_path = self.config.get("universal_config_path", None)

        # 初始化通用评估器
        if self.use_universal:
            self._init_universal_evaluator()

    def _init_universal_evaluator(self):
        """初始化通用评估器"""
        try:
            from .universal import (
                create_universal_engine,
                ConfigManager,
                EvaluationProfileBuilder
            )
            from .universal.semantic_matcher import SemanticMatcher, MultilingualTextProcessor

            # 创建语义匹配器
            self.semantic_matcher = SemanticMatcher()
            self.text_processor = MultilingualTextProcessor()

            # 加载配置
            if self.universal_config_path:
                config_manager = ConfigManager()
                self.profile = config_manager.load_profile(self.universal_config_path)
            else:
                # 使用默认配置
                config_manager = ConfigManager()
                self.profile = config_manager.load_default_profile()

            # 初始化LLM评估器（如果配置了）
            llm_config = self.config.get("llm_config")
            if llm_config and llm_config.get("enabled", False):
                from .universal import LLMEvaluator
                self.llm_evaluator = LLMEvaluator(llm_config)
            else:
                self.llm_evaluator = None

            self.universal_available = True
        except ImportError as e:
            self.universal_available = False
            import warnings
            warnings.warn(f"通用评估框架不可用，将使用传统评估方法: {e}")

    def evaluate(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> VisualScore:
        """评估视觉部分

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            VisualScore: 视觉评分
        """
        if self.use_universal and self.universal_available:
            return self._evaluate_with_universal(diagnosis, ground_truth)
        else:
            return self._evaluate_with_traditional(diagnosis, ground_truth)

    def _evaluate_with_universal(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> VisualScore:
        """使用通用框架评估"""
        # 检测语言
        text = (diagnosis.graph_features or "") + (diagnosis.causal_reasoning or "")
        language = self.text_processor.detect_language(text)

        # 构建评估上下文
        context = {
            "diagnosis": diagnosis,
            "ground_truth": ground_truth,
            "language": language
        }

        score = VisualScore()

        # 1. 特征完整性评估
        score.completeness = self._evaluate_completeness_universal(context)

        # 2. 特征准确性评估
        score.accuracy = self._evaluate_accuracy_universal(context)

        # 3. 特征详细度评估
        score.detail = self._evaluate_detail_universal(context)

        # 4. 图谱引用评估
        score.reference = self._evaluate_reference_universal(context)

        # 5. 无臆造评估
        score.no_fabrication = self._evaluate_no_fabrication_universal(context)

        # 计算总分
        weights = self.config.get("visual_weights", {})
        score.calculate_total(weights)

        return score

    def _evaluate_completeness_universal(self, context: Dict) -> float:
        """评估特征完整性（使用通用框架）"""
        diagnosis = context["diagnosis"]
        text = diagnosis.graph_features or ""

        # 从配置中获取多语言关键词
        visual_dimension = self._get_dimension_config("visual")
        if not visual_dimension:
            return self._calculate_feature_completeness(text, ["频率", "幅值", "波形", "频谱"])

        # 查找完整性评估标准
        completeness_criteria = self._find_criteria(visual_dimension, "completeness")
        if completeness_criteria:
            return self._evaluate_keywords_criteria(text, completeness_criteria, context["language"])

        # 回退到传统方法
        return self._calculate_feature_completeness(text, ["频率", "幅值", "波形", "频谱"])

    def _evaluate_accuracy_universal(self, context: Dict) -> float:
        """评估特征准确性（使用通用框架，支持LLM）"""
        diagnosis = context["diagnosis"]
        ground_truth = context["ground_truth"]
        text = diagnosis.graph_features or ""

        # 如果启用LLM评估
        if self.llm_evaluator:
            accuracy_criteria = self._find_criteria(self._get_dimension_config("visual"), "accuracy")
            if accuracy_criteria and accuracy_criteria.method == "llm":
                prompt = accuracy_criteria.llm_prompt or """
评估以下特征提取的准确性：

**诊断结果**：
{diagnosis}

**专家标注的特征**：
{ground_truth}

请给出0-100分的评分和理由。
"""
                llm_result = self.llm_evaluator.evaluate(
                    prompt,
                    diagnosis=text,
                    ground_truth=", ".join(ground_truth.features)
                )
                return llm_result.score

        # 使用语义匹配
        matched = 0
        for feature in ground_truth.features:
            match_result = self.semantic_matcher.match(text, feature, domain="industrial")
            if match_result.matched:
                matched += 1

        return (matched / len(ground_truth.features)) * 100 if ground_truth.features else 0.0

    def _evaluate_detail_universal(self, context: Dict) -> float:
        """评估特征详细度（使用通用框架）"""
        diagnosis = context["diagnosis"]
        text = diagnosis.graph_features or ""

        if not text:
            return 0.0

        # 长度分数
        length_score = min(len(text) / 100, 1.0) * 30

        # 多语言关键词分数
        detail_keywords_map = {
            "zh": ["具体", "数值", "显示"],
            "en": ["specific", "value", "shows"]
        }

        language = context["language"]
        keywords = detail_keywords_map.get(language, detail_keywords_map["zh"])
        keyword_count = sum(1 for kw in keywords if kw in text.lower())
        keyword_score = min(keyword_count * 10, 70)

        return length_score + keyword_score

    def _evaluate_reference_universal(self, context: Dict) -> float:
        """评估图谱引用（使用通用框架）"""
        diagnosis = context["diagnosis"]
        text = diagnosis.graph_features or ""

        # 多语言引用模式
        reference_patterns_map = {
            "zh": ["图", "图片", "图谱"],
            "en": ["figure", "image", "graph", "chart"]
        }

        language = context["language"]
        patterns = reference_patterns_map.get(language, reference_patterns_map["zh"])

        for pattern in patterns:
            if pattern in text.lower():
                return 100.0

        return 0.0

    def _evaluate_no_fabrication_universal(self, context: Dict) -> float:
        """评估无臆造（使用通用框架）"""
        diagnosis = context["diagnosis"]
        text = diagnosis.graph_features or ""

        # 多语言有效术语
        valid_terms_map = {
            "zh": ["频率", "幅值", "相位"],
            "en": ["frequency", "amplitude", "phase"]
        }

        language = context["language"]
        terms = valid_terms_map.get(language, valid_terms_map["zh"])

        term_count = sum(1 for term in terms if term in text.lower())
        threshold = 3
        score = min((term_count / threshold) * 100, 100) if term_count > 0 else 0

        return score

    def _evaluate_with_traditional(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> VisualScore:
        """使用传统方法评估（向后兼容）"""
        score = VisualScore()

        # 1. 特征完整性检查
        required_features = ["频率", "幅值", "波形", "频谱"]
        score.completeness = self._calculate_feature_completeness(
            diagnosis.graph_features, required_features
        )

        # 2. 特征准确性检查
        score.accuracy = self._calculate_feature_accuracy(
            diagnosis.graph_features, ground_truth.features
        )

        # 3. 特征详细度检查
        score.detail = self._calculate_feature_detail(diagnosis.graph_features)

        # 4. 图谱引用检查
        score.reference = self._check_image_reference(diagnosis.graph_features)

        # 5. 无臆造检查
        score.no_fabrication = self._check_no_fabrication(
            diagnosis.graph_features, ground_truth.features
        )

        # 计算总分
        weights = self.config.get("visual_weights", {})
        score.calculate_total(weights)

        return score

    # ===== 通用框架辅助方法 =====

    def _get_dimension_config(self, dimension_name: str):
        """获取维度配置"""
        if hasattr(self, 'profile') and self.profile:
            for dimension in self.profile.dimensions:
                if dimension.name == dimension_name:
                    return dimension
        return None

    def _find_criteria(self, dimension_config, criteria_name: str):
        """查找评估标准"""
        if dimension_config:
            for criteria in dimension_config.criteria:
                if criteria.name == criteria_name or criteria_name in criteria.name.lower():
                    return criteria
        return None

    def _evaluate_keywords_criteria(self, text: str, criteria, language: str) -> float:
        """评估关键词标准"""
        if not criteria.required_keywords and not criteria.optional_keywords:
            return 0.0

        # 获取对应语言的关键词
        required_keywords = criteria.required_keywords.get(language, []) if criteria.required_keywords else []
        optional_keywords = criteria.optional_keywords.get(language, []) if criteria.optional_keywords else []

        # 必需关键词
        required_count = sum(1 for kw in required_keywords if kw in text)
        required_score = (required_count / len(required_keywords)) * 100 if required_keywords else 100

        # 可选关键词
        optional_count = sum(1 for kw in optional_keywords if kw in text)
        optional_score = (optional_count / len(optional_keywords)) * 50 if optional_keywords else 0

        # 综合分数（必需占70%，可选占30%）
        return required_score * 0.7 + optional_score * 0.3

    # ===== 传统评估方法（向后兼容） =====

    def _calculate_feature_completeness(self, features_text: str, required: list) -> float:
        """计算特征完整性"""
        if not features_text:
            return 0.0

        basic_features = ["峰值", "频率", "幅值", "相位", "趋势", "波形", "频谱"]
        text_lower = features_text.lower()
        present = sum(1 for f in basic_features if f in text_lower)

        return (present / len(basic_features)) * 100

    def _calculate_feature_accuracy(self, features_text: str, ground_truth_features: list) -> float:
        """计算特征准确性（使用语义匹配）"""
        if not features_text or not ground_truth_features:
            return 0.0

        matched = 0
        for gf in ground_truth_features:
            if hasattr(self, 'semantic_matcher'):
                match_result = self.semantic_matcher.match(features_text, gf, domain="industrial")
                if match_result.matched:
                    matched += 1
            elif gf.lower() in features_text.lower():
                matched += 1

        return (matched / len(ground_truth_features)) * 100 if ground_truth_features else 0.0

    def _calculate_feature_detail(self, features_text: str) -> float:
        """计算特征详细度"""
        if not features_text:
            return 0.0

        detail_indicators = ["具体", "数值", "微米", "Hz", "度", "μm", "描述", "显示", "表明"]
        text_lower = features_text.lower()
        detail_count = sum(1 for ind in detail_indicators if ind in text_lower)
        length_score = min(len(features_text) / 500, 1.0) * 50

        return min(length_score + (detail_count / len(detail_indicators)) * 50, 100)

    def _check_image_reference(self, features_text: str) -> float:
        """检查是否正确引用图片名称"""
        if not features_text:
            return 0.0

        reference_patterns = ["图", "图片", "png", "jpg", "图像", "图谱"]
        text_lower = features_text.lower()
        has_reference = any(pattern in text_lower for pattern in reference_patterns)

        return 100 if has_reference else 0.0

    def _check_no_fabrication(self, features_text: str, ground_truth_features: list) -> float:
        """检查无臆造"""
        if not features_text:
            return 0.0

        valid_terms = ["频率", "幅值", "相位", "波形", "频谱", "趋势", "振动", "转速", "GAP", "1X", "2X", "0.5X"]
        text_lower = features_text.lower()
        valid_count = sum(1 for term in valid_terms if term in text_lower)

        return min((valid_count / len(valid_terms)) * 100, 100)
