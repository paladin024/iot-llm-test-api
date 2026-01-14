"""评估标准配置基类

支持可配置的评估标准，适用于不同领域和语言
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
import yaml
import json


@dataclass
class KeywordConfig:
    """关键词配置"""
    keywords: List[str] = field(default_factory=list)
    weight: float = 1.0
    multilingual: Dict[str, List[str]] = field(default_factory=dict)  # 语言变体


@dataclass
class EvaluationCriteria:
    """评估标准配置"""
    name: str  # 评估标准名称
    description: str = ""  # 描述
    weight: float = 1.0  # 权重
    enabled: bool = True  # 是否启用

    # 评估方法配置
    method: str = "keyword"  # keyword, llm, hybrid, regex
    threshold: Optional[float] = None  # 阈值

    # 关键词配置（用于keyword方法）
    required_keywords: List[str] = field(default_factory=list)
    optional_keywords: List[str] = field(default_factory=list)
    exclude_keywords: List[str] = field(default_factory=list)

    # 多语言配置
    multilingual_keywords: Dict[str, List[str]] = field(default_factory=dict)

    # LLM评估配置
    llm_prompt_template: Optional[str] = None
    llm_evaluation_criteria: List[str] = field(default_factory=list)

    # 评分配置
    score_range: tuple = (0, 100)  # 分数范围
    scoring_rules: Dict[str, Any] = field(default_factory=dict)


    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "name": self.name,
            "description": self.description,
            "weight": self.weight,
            "enabled": self.enabled,
            "method": self.method,
            "threshold": self.threshold,
            "required_keywords": self.required_keywords,
            "optional_keywords": self.optional_keywords,
            "exclude_keywords": self.exclude_keywords,
            "multilingual_keywords": self.multilingual_keywords,
            "llm_prompt_template": self.llm_prompt_template,
            "llm_evaluation_criteria": self.llm_evaluation_criteria,
            "score_range": self.score_range,
            "scoring_rules": self.scoring_rules
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EvaluationCriteria':
        """从字典创建"""
        return cls(**data)


@dataclass
class DimensionConfig:
    """评估维度配置（如视觉、分析、诊断）"""
    name: str  # 维度名称
    display_name: str = ""  # 显示名称
    description: str = ""
    enabled: bool = True
    weight: float = 1.0

    # 评估标准列表
    criteria: List[EvaluationCriteria] = field(default_factory=list)

    # 多语言支持
    supported_languages: List[str] = field(default_factory=lambda: ["zh", "en"])

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "enabled": self.enabled,
            "weight": self.weight,
            "criteria": [c.to_dict() for c in self.criteria],
            "supported_languages": self.supported_languages
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DimensionConfig':
        """从字典创建"""
        criteria = [EvaluationCriteria.from_dict(c) for c in data.get("criteria", [])]
        data["criteria"] = criteria
        return cls(**data)


@dataclass
class EvaluationProfile:
    """评估配置文件

    定义完整的评估标准体系
    """
    profile_name: str  # 配置文件名称
    version: str = "1.0"  # 版本
    description: str = ""  # 描述
    domain: str = "general"  # 领域: general, industrial, medical, etc.

    # 支持的语言
    supported_languages: List[str] = field(default_factory=lambda: ["zh", "en"])
    default_language: str = "zh"

    # 评估维度配置
    dimensions: List[DimensionConfig] = field(default_factory=list)

    # LLM评估配置
    llm_evaluator: Optional[Dict[str, Any]] = None

    # 全局设置
    global_settings: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "profile_name": self.profile_name,
            "version": self.version,
            "description": self.description,
            "domain": self.domain,
            "supported_languages": self.supported_languages,
            "default_language": self.default_language,
            "dimensions": [d.to_dict() for d in self.dimensions],
            "llm_evaluator": self.llm_evaluator,
            "global_settings": self.global_settings
        }

    def save(self, file_path: str):
        """保存到文件"""
        with open(file_path, 'w', encoding='utf-8') as f:
            if file_path.endswith('.yaml') or file_path.endswith('.yml'):
                yaml.dump(self.to_dict(), f, allow_unicode=True, default_flow_style=False)
            else:
                json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, file_path: str) -> 'EvaluationProfile':
        """从文件加载"""
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.endswith('.yaml') or file_path.endswith('.yml'):
                data = yaml.safe_load(f)
            else:
                data = json.load(f)

        dimensions = [DimensionConfig.from_dict(d) for d in data.get("dimensions", [])]
        data["dimensions"] = dimensions
        return cls(**data)

    def get_dimension(self, name: str) -> Optional[DimensionConfig]:
        """获取指定维度的配置"""
        for dim in self.dimensions:
            if dim.name == name:
                return dim
        return None

    def get_enabled_dimensions(self) -> List[DimensionConfig]:
        """获取启用的维度"""
        return [d for d in self.dimensions if d.enabled]


class EvaluationProfileBuilder:
    """评估配置文件构建器

    用于快速创建评估配置
    """

    def __init__(self, profile_name: str, domain: str = "general"):
        self.profile = EvaluationProfile(
            profile_name=profile_name,
            domain=domain
        )

    def add_dimension(self, name: str, display_name: str = "", weight: float = 1.0,
                     description: str = "") -> 'EvaluationProfileBuilder':
        """添加评估维度"""
        dimension = DimensionConfig(
            name=name,
            display_name=display_name or name,
            weight=weight,
            description=description
        )
        self.profile.dimensions.append(dimension)
        return self

    def add_criteria(self, dimension_name: str, criteria: EvaluationCriteria) -> 'EvaluationProfileBuilder':
        """添加评估标准"""
        dimension = self.get_dimension(dimension_name)
        if dimension:
            dimension.criteria.append(criteria)
        return self

    def add_keyword_criteria(self, dimension_name: str, name: str,
                            required: List[str], optional: List[str] = None,
                            weight: float = 1.0) -> 'EvaluationProfileBuilder':
        """添加关键词评估标准"""
        criteria = EvaluationCriteria(
            name=name,
            method="keyword",
            required_keywords=required,
            optional_keywords=optional or [],
            weight=weight
        )
        return self.add_criteria(dimension_name, criteria)

    def set_llm_evaluator(self, model: str, api_key: str = "",
                         base_url: str = "") -> 'EvaluationProfileBuilder':
        """设置LLM评估器"""
        self.profile.llm_evaluator = {
            "model": model,
            "api_key": api_key,
            "base_url": base_url
        }
        return self

    def build(self) -> EvaluationProfile:
        """构建配置文件"""
        return self.profile

    def get_dimension(self, name: str) -> Optional[DimensionConfig]:
        """获取指定维度"""
        return self.profile.get_dimension(name)
