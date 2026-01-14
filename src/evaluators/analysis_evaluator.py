"""分析部分评估器 - 通用框架版本

使用通用评估框架进行分析推理评估，支持:
- 可配置的评估标准（YAML配置）
- 多语言支持（中文、英文、混合语言）
- 可选的LLM辅助评估
- 语义匹配
"""

from typing import Dict, Any, Optional
from .base import BaseEvaluator
from ..models.diagnosis import DiagnosisResult
from ..models.case import GroundTruth
from ..models.score import AnalysisScore


class AnalysisEvaluator(BaseEvaluator):
    """分析部分评估器 - 通用框架版本

    评估项:
    1. 推理逻辑 (logic) - 因果链推理是否逻辑清晰
    2. 证据充分性 (evidence) - 推理是否有理有据
    3. 逻辑闭环 (closure) - 因果链是否形成闭环
    4. 无捏造 (no_fabrication) - 是否基于真实特征推理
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
                ConfigManager,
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

    def evaluate(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> AnalysisScore:
        """评估分析部分

        Args:
            diagnosis: 诊断结果
            ground_truth: 真值标注

        Returns:
            AnalysisScore: 分析评分
        """
        if self.use_universal and self.universal_available:
            return self._evaluate_with_universal(diagnosis, ground_truth)
        else:
            return self._evaluate_with_traditional(diagnosis, ground_truth)

    def _evaluate_with_universal(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> AnalysisScore:
        """使用通用框架评估"""
        reasoning = diagnosis.causal_reasoning
        if not reasoning:
            return AnalysisScore()

        # 检测语言
        text = reasoning + (diagnosis.graph_features or "")
        language = self.text_processor.detect_language(text)

        # 构建评估上下文
        context = {
            "diagnosis": diagnosis,
            "ground_truth": ground_truth,
            "language": language
        }

        score = AnalysisScore()

        # 1. 推理逻辑检查
        score.logic = self._check_reasoning_logic_universal(reasoning, context)

        # 2. 证据充分性检查
        score.evidence = self._check_evidence_sufficiency_universal(reasoning, context)

        # 3. 逻辑闭环检查
        score.closure = self._check_logical_closure_universal(reasoning, context)

        # 4. 无捏造检查
        score.no_fabrication = self._check_no_fabrication_universal(reasoning, ground_truth, context)

        # 计算总分
        weights = self.config.get("analysis_weights", {})
        score.calculate_total(weights)

        return score

    def _check_reasoning_logic_universal(self, reasoning: str, context: Dict) -> float:
        """检查推理逻辑（使用通用框架，支持多语言）"""
        if not reasoning:
            return 0.0

        language = context["language"]

        # 多语言逻辑连接词
        logic_indicators_map = {
            "zh": ["因此", "所以", "由于", "因为", "导致", "表明", "显示", "分析", "判断", "推断", "可见", "由此"],
            "en": ["therefore", "because", "due to", "causes", "indicates", "shows", "analyze", "determine", "infer", "thus", "hence"]
        }

        # 多语言推理步骤指示词
        step_indicators_map = {
            "zh": ["首先", "其次", "然后", "最后", "进一步"],
            "en": ["first", "second", "then", "finally", "furthermore"]
        }

        logic_indicators = logic_indicators_map.get(language, logic_indicators_map["zh"])
        step_indicators = step_indicators_map.get(language, step_indicators_map["zh"])

        text_lower = reasoning.lower()
        logic_count = sum(1 for ind in logic_indicators if ind in text_lower)
        step_count = sum(1 for ind in step_indicators if ind in text_lower)

        return min(((logic_count + step_count * 2) / 15) * 100, 100)

    def _check_evidence_sufficiency_universal(self, reasoning: str, context: Dict) -> float:
        """检查证据充分性（使用通用框架，支持多语言）"""
        if not reasoning:
            return 0.0

        language = context["language"]

        # 多语言证据指示词
        evidence_indicators_map = {
            "zh": ["从图谱", "从波形", "从频谱", "从趋势", "如图", "显示", "表明", "可见"],
            "en": ["from graph", "from waveform", "from spectrum", "from trend", "as shown", "shows", "indicates", "evident"]
        }

        evidence_indicators = evidence_indicators_map.get(language, evidence_indicators_map["zh"])

        text_lower = reasoning.lower()
        evidence_count = sum(1 for ind in evidence_indicators if ind in text_lower)

        # 检查推理长度
        length_score = min(len(reasoning) / 200, 1.0) * 50

        return min(length_score + (evidence_count / len(evidence_indicators)) * 50, 100)

    def _check_logical_closure_universal(self, reasoning: str, context: Dict) -> float:
        """检查逻辑闭环（使用通用框架，支持多语言）"""
        if not reasoning:
            return 0.0

        language = context["language"]

        # 多语言结论指示词
        closure_indicators_map = {
            "zh": ["综上", "因此", "结论", "可以确定", "判断为", "诊断为", "属于"],
            "en": ["in conclusion", "therefore", "conclusion", "can be determined", "diagnosed as", "belongs to"]
        }

        closure_indicators = closure_indicators_map.get(language, closure_indicators_map["zh"])

        text_lower = reasoning.lower()
        has_closure = any(ind in text_lower for ind in closure_indicators)

        return 100 if has_closure else 50

    def _check_no_fabrication_universal(self, reasoning: str, ground_truth: GroundTruth, context: Dict) -> float:
        """检查无捏造（使用通用框架，支持语义匹配）"""
        if not reasoning:
            return 0.0

        # 如果有真值推理，计算相似度
        if ground_truth.reasoning:
            gt_lower = ground_truth.reasoning.lower()
            reasoning_lower = reasoning.lower()

            # 精确相似度
            common_words = set(gt_lower.split()) & set(reasoning_lower.split())
            exact_similarity = len(common_words) / max(len(gt_lower.split()), 1)

            # 语义相似度
            semantic_similarity = self._calculate_semantic_similarity_universal(reasoning_lower, gt_lower)

            # 综合考虑
            combined_similarity = max(exact_similarity, semantic_similarity)
            return min(combined_similarity * 100, 100)

        return 70.0  # 默认分数

    def _calculate_semantic_similarity_universal(self, text1: str, text2: str) -> float:
        """计算两个文本之间的语义相似度（使用语义匹配器）"""
        if hasattr(self, 'semantic_matcher'):
            # 使用语义匹配器计算相似度
            keywords1 = self._extract_semantic_keywords(text1)
            keywords2 = self._extract_semantic_keywords(text2)

            if not keywords2:
                return 0.0

            overlap = keywords1 & keywords2
            return len(overlap) / max(len(keywords2), 1)
        else:
            # 回退到关键词匹配
            common_words = set(text1.split()) & set(text2.split())
            return len(common_words) / max(len(set(text2.split())), 1)

    def _extract_semantic_keywords(self, text: str) -> set:
        """从文本中提取语义关键词"""
        keywords = set()
        semantic_map = self._get_semantic_keywords_universal()

        for keyword, variants in semantic_map.items():
            if keyword in text:
                keywords.add(keyword)
            for variant in variants:
                if variant in text:
                    keywords.add(keyword)

        return keywords

    def _get_semantic_keywords_universal(self) -> dict:
        """获取语义关键词映射表（多语言支持）"""
        return {
            # 故障特征相关
            '摩擦': ['动静摩擦', '汽封摩擦', '径向摩擦', '碰摩', '摩擦故障', 'rub', 'friction'],
            '不平衡': ['转子不平衡', '质量不平衡', '突发不平衡', '渐变不平衡', '不平衡故障', 'imbalance', 'unbalance'],
            '弯曲': ['轴弯曲', '转子弯曲', '热弯曲', '弯曲故障', 'bend', 'bow'],
            '临界响应': ['临界响应大', '临界转速响应', '过临界', '临界', 'critical response'],
            '喘振': ['旋转失速', '喘振故障', 'surge', 'stall'],
            '不对中': ['转子不对中', '对中不良', '对中偏差', 'misalignment'],
            '油膜振荡': ['油膜涡动', '油膜振荡', 'oil whip', 'oil whirl'],

            # 振动特征相关
            '频率': ['频率成分', '基频', '倍频', '1x', '2x', '0.5x', '工频', '谐波', 'frequency'],
            '幅值': ['振动幅值', '振幅', '通频', '振幅值', 'amplitude', 'vibration'],
            '相位': ['相位角', '相位变化', '相位角度', 'phase'],
            '波形': ['波形图', '时域波形', '正弦波', '波形形态', 'waveform'],
            '频谱': ['频谱图', '频率谱', '幅值谱', '频域', 'spectrum'],

            # 因果关系相关
            '导致': ['引起', '造成', '产生', '诱发', 'causes', 'leads to', 'induces'],
            '表明': ['显示', '说明', '可见', '可以看出', 'indicates', 'shows', 'suggests'],
            '分析': ['判断', '推断', '认为', '诊断', 'analyze', 'determine', 'diagnose'],

            # 证据来源相关
            '图谱': ['频谱图', '波形图', '趋势图', '振动图谱', 'graph', 'chart', 'plot'],
            '数据': ['振动数据', '监测数据', '特征数据', 'data', 'measurements'],
        }

    def _evaluate_with_traditional(self, diagnosis: DiagnosisResult, ground_truth: GroundTruth) -> AnalysisScore:
        """使用传统方法评估（向后兼容）"""
        score = AnalysisScore()

        reasoning = diagnosis.causal_reasoning
        if not reasoning:
            return score

        # 1. 推理逻辑检查
        score.logic = self._check_reasoning_logic(reasoning)

        # 2. 证据充分性检查
        score.evidence = self._check_evidence_sufficiency(reasoning, diagnosis.graph_features)

        # 3. 逻辑闭环检查
        score.closure = self._check_logical_closure(reasoning)

        # 4. 无捏造检查
        score.no_fabrication = self._check_no_fabrication(reasoning, ground_truth)

        # 计算总分
        weights = self.config.get("analysis_weights", {})
        score.calculate_total(weights)

        return score

    # ===== 传统评估方法（向后兼容） =====

    def _check_reasoning_logic(self, reasoning: str) -> float:
        """检查推理逻辑"""
        if not reasoning:
            return 0.0

        logic_indicators = [
            "因此", "所以", "由于", "因为", "导致", "表明", "显示",
            "分析", "判断", "推断", "可见", "由此"
        ]

        text_lower = reasoning.lower()
        logic_count = sum(1 for ind in logic_indicators if ind in text_lower)

        step_indicators = ["首先", "其次", "然后", "最后", "进一步"]
        step_count = sum(1 for ind in step_indicators if ind in text_lower)

        return min(((logic_count + step_count * 2) / 15) * 100, 100)

    def _check_evidence_sufficiency(self, reasoning: str, features: str) -> float:
        """检查证据充分性"""
        if not reasoning:
            return 0.0

        evidence_indicators = [
            "从图谱", "从波形", "从频谱", "从趋势",
            "如图", "显示", "表明", "可见"
        ]

        text_lower = reasoning.lower()
        evidence_count = sum(1 for ind in evidence_indicators if ind in text_lower)

        length_score = min(len(reasoning) / 200, 1.0) * 50

        return min(length_score + (evidence_count / len(evidence_indicators)) * 50, 100)

    def _check_logical_closure(self, reasoning: str) -> float:
        """检查逻辑闭环"""
        if not reasoning:
            return 0.0

        closure_indicators = [
            "综上", "因此", "结论", "可以确定", "判断为",
            "诊断为", "属于"
        ]

        text_lower = reasoning.lower()
        has_closure = any(ind in text_lower for ind in closure_indicators)

        return 100 if has_closure else 50

    def _check_no_fabrication(self, reasoning: str, ground_truth: GroundTruth) -> float:
        """检查无捏造（支持语义匹配）"""
        if not reasoning:
            return 0.0

        if ground_truth.reasoning:
            gt_lower = ground_truth.reasoning.lower()
            reasoning_lower = reasoning.lower()

            common_words = set(gt_lower.split()) & set(reasoning_lower.split())
            exact_similarity = len(common_words) / max(len(gt_lower.split()), 1)

            semantic_similarity = self._calculate_semantic_similarity(reasoning_lower, gt_lower)

            combined_similarity = max(exact_similarity, semantic_similarity)

            return min(combined_similarity * 100, 100)

        return 70.0

    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本之间的语义相似度"""
        semantic_keywords = self._get_semantic_keywords()

        keywords1 = set()
        for keyword, variants in semantic_keywords.items():
            if keyword in text1:
                keywords1.add(keyword)
            for variant in variants:
                if variant in text1:
                    keywords1.add(keyword)

        keywords2 = set()
        for keyword, variants in semantic_keywords.items():
            if keyword in text2:
                keywords2.add(keyword)
            for variant in variants:
                if variant in text2:
                    keywords2.add(keyword)

        if not keywords2:
            return 0.0

        overlap = keywords1 & keywords2
        semantic_sim = len(overlap) / max(len(keywords2), 1)

        return semantic_sim

    def _get_semantic_keywords(self) -> dict:
        """获取语义关键词映射表"""
        return {
            '摩擦': ['动静摩擦', '汽封摩擦', '径向摩擦', '碰摩', '摩擦故障'],
            '不平衡': ['转子不平衡', '质量不平衡', '突发不平衡', '渐变不平衡', '不平衡故障'],
            '弯曲': ['轴弯曲', '转子弯曲', '热弯曲', '弯曲故障'],
            '临界响应': ['临界响应大', '临界转速响应', '过临界', '临界'],
            '喘振': ['旋转失速', '喘振故障'],
            '不对中': ['转子不对中', '对中不良', '对中偏差'],
            '油膜振荡': ['油膜涡动', '油膜振荡'],
            '频率': ['频率成分', '基频', '倍频', '1x', '2x', '0.5x', '工频', '谐波'],
            '幅值': ['振动幅值', '振幅', '通频', '振幅值'],
            '相位': ['相位角', '相位变化', '相位角度'],
            '波形': ['波形图', '时域波形', '正弦波', '波形形态'],
            '频谱': ['频谱图', '频率谱', '幅值谱', '频域'],
            '导致': ['引起', '造成', '产生', '诱发'],
            '表明': ['显示', '说明', '可见', '可以看出'],
            '分析': ['判断', '推断', '认为', '诊断'],
            '图谱': ['频谱图', '波形图', '趋势图', '振动图谱'],
            '数据': ['振动数据', '监测数据', '特征数据'],
        }
