"""语义匹配器

支持多语言、多领域的语义相似度计算
"""

import re
import logging
from typing import Dict, List, Set, Optional, Tuple, Any
from collections import defaultdict
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SemanticMatch:
    """语义匹配结果"""
    matched: bool  # 是否匹配
    similarity: float  # 相似度 0-1
    match_type: str  # 匹配类型: exact, semantic, partial, fuzzy
    matched_terms: List[str]  # 匹配的术语
    reason: str  # 匹配理由


class SemanticMatcher:
    """语义匹配器

    支持多语言关键词匹配、语义变体匹配和模糊匹配
    """

    def __init__(self):
        """初始化语义匹配器"""
        # 加载默认的语义映射
        self.semantic_maps = self._load_default_semantic_maps()

        # 多语言关键词映射
        self.multilingual_keywords = self._load_multilingual_keywords()

    def match(self, text: str, target: str,
              domain: str = "industrial") -> SemanticMatch:
        """匹配文本与目标

        Args:
            text: 要匹配的文本
            target: 目标术语/关键词
            domain: 领域（用于选择语义映射）

        Returns:
            SemanticMatch对象
        """
        # 1. 精确匹配
        if target.lower() in text.lower():
            return SemanticMatch(
                matched=True,
                similarity=1.0,
                match_type="exact",
                matched_terms=[target],
                reason=f"精确匹配: {target}"
            )

        # 2. 语义变体匹配
        semantic_result = self._semantic_match(text, target, domain)
        if semantic_result.matched:
            return semantic_result

        # 3. 部分匹配
        partial_result = self._partial_match(text, target)
        if partial_result.matched:
            return partial_result

        # 4. 模糊匹配
        fuzzy_result = self._fuzzy_match(text, target)
        return fuzzy_result

    def match_any(self, text: str, targets: List[str],
                 domain: str = "industrial") -> Tuple[bool, List[str]]:
        """检查文本是否匹配任意目标

        Args:
            text: 要匹配的文本
            targets: 目标术语列表
            domain: 领域

        Returns:
            (是否匹配, 匹配的目标列表)
        """
        matched_targets = []
        for target in targets:
            result = self.match(text, target, domain)
            if result.matched:
                matched_targets.append(target)

        return (len(matched_targets) > 0, matched_targets)

    def _semantic_match(self, text: str, target: str,
                        domain: str) -> SemanticMatch:
        """语义变体匹配"""
        text_lower = text.lower()
        target_lower = target.lower()

        # 获取目标的语义变体
        variants = self._get_semantic_variants(target, domain)

        for variant in variants:
            if variant.lower() in text_lower:
                return SemanticMatch(
                    matched=True,
                    similarity=0.9,
                    match_type="semantic",
                    matched_terms=[variant],
                    reason=f"语义匹配: {target} -> {variant}"
                )

        return SemanticMatch(
            matched=False,
            similarity=0.0,
            match_type="semantic",
            matched_terms=[],
            reason="无语义匹配"
        )

    def _partial_match(self, text: str, target: str) -> SemanticMatch:
        """部分匹配（包含关系）"""
        text_lower = text.lower()
        target_lower = target.lower()
        target_words = set(target_lower.split())

        # 检查是否包含目标的主要词
        matched_words = []
        for word in target_words:
            if len(word) > 1 and word in text_lower:
                matched_words.append(word)

        if matched_words:
            similarity = len(matched_words) / len(target_words)
            return SemanticMatch(
                matched=True,
                similarity=similarity,
                match_type="partial",
                matched_terms=matched_words,
                reason=f"部分匹配: {matched_words}"
            )

        return SemanticMatch(
            matched=False,
            similarity=0.0,
            match_type="partial",
            matched_terms=[],
            reason="无部分匹配"
        )

    def _fuzzy_match(self, text: str, target: str) -> SemanticMatch:
        """模糊匹配（基于编辑距离）"""
        # 简化实现：检查是否有相似的关键词
        text_words = set(text.lower().split())
        target_words = set(target.lower().split())

        # 找出相似的词
        similar_words = []
        for t_word in target_words:
            for text_word in text_words:
                if self._are_similar(t_word, text_word):
                    similar_words.append((t_word, text_word))

        if similar_words:
            similarity = len(similar_words) / len(target_words)
            return SemanticMatch(
                matched=True,
                similarity=similarity * 0.7,  # 模糊匹配降低权重
                match_type="fuzzy",
                matched_terms=[f"{a}->{b}" for a, b in similar_words],
                reason=f"模糊匹配: {similar_words}"
            )

        return SemanticMatch(
            matched=False,
            similarity=0.0,
            match_type="fuzzy",
            matched_terms=[],
            reason="无模糊匹配"
        )

    def _are_similar(self, word1: str, word2: str, threshold: float = 0.7) -> bool:
        """判断两个词是否相似

        Args:
            word1, word2: 要比较的词
            threshold: 相似度阈值

        Returns:
            是否相似
        """
        if word1 == word2:
            return True

        # 简化的相似度计算
        # 使用编辑距离的简化版本
        len1, len2 = len(word1), len(word2)

        # 长度差异太大不相似
        if abs(len1 - len2) / max(len1, len2) > 0.5:
            return False

        # 计算公共字符数
        common = sum(1 for c in word1 if c in word2)
        similarity = common / max(len1, len2)

        return similarity >= threshold

    def _get_semantic_variants(self, term: str, domain: str) -> List[str]:
        """获取术语的语义变体

        Args:
            term: 术语
            domain: 领域

        Returns:
            语义变体列表
        """
        variants = []

        # 从语义映射中查找
        if domain in self.semantic_maps:
            for key, values in self.semantic_maps[domain].items():
                if term == key or term in key or key in term:
                    variants.extend(values)

        # 从多语言关键词中查找
        if term in self.multilingual_keywords:
            variants.extend(self.multilingual_keywords[term].get("variants", []))

        return list(set(variants))  # 去重

    def _load_default_semantic_maps(self) -> Dict[str, Dict[str, List[str]]]:
        """加载默认的语义映射"""
        return {
            "industrial": {
                # 故障类型映射
                "断叶片": ["叶片断裂", "叶片损伤", "叶片损伤断裂", "转子叶片损伤断裂", "blade break", "blade damage"],
                "不平衡": ["转子不平衡", "质量不平衡", "突发性不平衡", "突发不平衡", "imbalance", "unbalance"],
                "摩擦": ["汽封摩擦", "动静摩擦", "径向摩擦", "碰摩", "rub", "friction"],
                "弯曲": ["轴弯曲", "转子弯曲", "转子热弯曲", "热弯曲", "bend", "bending", "thermal bow"],
                "喘振": ["旋转失速", "surge", "rotating stall"],
                "不对中": ["转子不对中", "对中不良", "misalignment"],
                "油膜振荡": ["油膜涡动", "oil whip", "oil whirl"],

                # 特征映射
                "频率": ["频率成分", "基频", "倍频", "1x", "2x", "0.5x", "工频", "谐波", "frequency", "hz"],
                "幅值": ["振幅", "振动幅值", "通频", "振幅值", "amplitude", "vibration amplitude"],
                "相位": ["相位角", "相位变化", "phase", "phase angle"],
                "波形": ["波形图", "时域波形", "正弦波", "waveform", "time domain"],
                "频谱": ["频谱图", "频率谱", "幅值谱", "spectrum", "fft"],
                "趋势": ["趋势变化", "变化趋势", "trend"],

                # 连接词映射（多语言）
                "因此": ["所以", "故而", "therefore", "thus", "consequently"],
                "因为": ["由于", "基于", "because", "since", "due to"],
                "导致": ["引起", "造成", "leads to", "causes", "results in"],
                "表明": ["显示", "说明", "可见", "shows", "indicates", "demonstrates"],
            },
            "medical": {
                # 医疗领域的语义映射可以在这里扩展
            }
        }

    def _load_multilingual_keywords(self) -> Dict[str, Dict[str, Any]]:
        """加载多语言关键词映射"""
        return {
            # 故障诊断相关
            "故障类型": {
                "en": ["fault type", "failure type", "fault"],
                "variants": ["诊断", "判断", "diagnosis", "determination"]
            },
            "严重程度": {
                "en": ["severity", "severity level", "seriousness"],
                "variants": ["等级", "级别", "level", "grade"]
            },
            "建议": {
                "en": ["suggestion", "recommendation", "advice"],
                "variants": ["措施", "方案", "measure", "solution"]
            },

            # 连接词
            "因此": {
                "en": ["therefore", "thus", "consequently", "hence"],
                "variants": ["所以", "故而"]
            },
            "因为": {
                "en": ["because", "since", "due to", "as"],
                "variants": ["由于", "基于"]
            },
            "表明": {
                "en": ["shows", "indicates", "demonstrates", "suggests"],
                "variants": ["显示", "说明", "可见"]
            },
        }


class MultilingualTextProcessor:
    """多语言文本处理器

    检测文本语言并进行相应的预处理
    """

    # 语言特征关键词
    LANGUAGE_FEATURES = {
        "zh": ["的", "是", "了", "在", "和", "与", "及", "为", "有"],
        "en": ["the", "is", "of", "and", "in", "to", "for", "with", "at"],
        "zh_en_mixed": []  # 混合语言
    }

    def __init__(self):
        """初始化"""
        self.semantic_matcher = SemanticMatcher()

    def detect_language(self, text: str) -> str:
        """检测文本的主要语言

        Args:
            text: 要检测的文本

        Returns:
            语言代码: zh, en, zh_en_mixed
        """
        if not text:
            return "zh"

        text_lower = text.lower()

        # 统计各语言特征词的出现次数
        zh_count = sum(1 for kw in self.LANGUAGE_FEATURES["zh"] if kw in text_lower)
        en_count = sum(1 for kw in self.LANGUAGE_FEATURES["en"] if kw in text_lower)

        # 计算总词数（粗略估计）
        total_chars = len(text)
        zh_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')  # 中文字符

        # 判断
        if zh_chars > total_chars * 0.3 and en_count < 5:
            return "zh"
        elif en_count > 5 and zh_chars < total_chars * 0.2:
            return "en"
        else:
            return "zh_en_mixed"

    def normalize_text(self, text: str, target_language: str = "zh") -> str:
        """标准化文本到目标语言

        Args:
            text: 原始文本
            target_language: 目标语言

        Returns:
            标准化后的文本
        """
        detected_lang = self.detect_language(text)

        # 如果已经是目标语言，直接返回
        if detected_lang == target_language or target_language == "zh_en_mixed":
            return text

        # 如果需要转换，这里可以添加翻译逻辑
        # 目前简化处理：直接返回原文
        return text

    def extract_keywords(self, text: str, language: str = "auto") -> List[str]:
        """提取文本中的关键词

        Args:
            text: 输入文本
            language: 语言（auto=自动检测）

        Returns:
            关键词列表
        """
        if language == "auto":
            language = self.detect_language(text)

        # 根据语言使用不同的分词策略
        if language == "zh":
            # 中文：按空格和标点分词
            import re
            words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)
        elif language == "en":
            # 英文：按空格分词
            words = text.split()
        else:
            # 混合：组合策略
            import re
            words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)

        # 过滤停用词和短词
        stopwords = self._get_stopwords(language)
        keywords = [w for w in words if len(w) > 1 and w not in stopwords]

        return keywords

    def _get_stopwords(self, language: str) -> Set[str]:
        """获取停用词列表

        Args:
            language: 语言代码

        Returns:
            停用词集合
        """
        if language == "zh":
            return {"的", "是", "了", "在", "和", "与", "或", "及", "为", "有", "不", "也", "都", "这", "那"}
        elif language == "en":
            return {"the", "is", "of", "and", "in", "to", "for", "with", "at", "on", "as", "by"}
        else:
            return set()
