"""评估配置加载器

支持从YAML/JSON文件加载评估配置，并提供配置验证和合并功能
"""

import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from .base_config import EvaluationProfile, EvaluationCriteria, DimensionConfig

logger = logging.getLogger(__name__)


class ConfigLoader:
    """评估配置加载器"""

    # 默认配置文件路径
    DEFAULT_CONFIG_PATH = Path(__file__).parent / "default_config.yaml"

    def __init__(self, config_dir: Optional[str] = None):
        """初始化配置加载器

        Args:
            config_dir: 自定义配置目录路径
        """
        self.config_dir = Path(config_dir) if config_dir else None
        self._cache: Dict[str, EvaluationProfile] = {}

    def load_profile(self, profile_name: str,
                     config_path: Optional[str] = None) -> EvaluationProfile:
        """加载评估配置文件

        Args:
            profile_name: 配置文件名称（不含扩展名）
            config_path: 配置文件完整路径（优先使用）

        Returns:
            EvaluationProfile对象
        """
        # 检查缓存
        if profile_name in self._cache:
            logger.debug(f"从缓存加载配置: {profile_name}")
            return self._cache[profile_name]

        # 确定配置文件路径
        if config_path:
            file_path = Path(config_path)
        elif self.config_dir:
            file_path = self.config_dir / f"{profile_name}.yaml"
        else:
            # 使用默认配置
            file_path = self.DEFAULT_CONFIG_PATH

        if not file_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {file_path}")

        # 加载配置
        logger.info(f"加载评估配置: {file_path}")
        profile = EvaluationProfile.load(str(file_path))

        # 验证配置
        self._validate_profile(profile)

        # 缓存配置
        self._cache[profile_name] = profile

        return profile

    def load_default_profile(self) -> EvaluationProfile:
        """加载默认配置文件"""
        return self.load_profile("default_config")

    def merge_profiles(self, base_profile: EvaluationProfile,
                      override_profile: EvaluationProfile) -> EvaluationProfile:
        """合并两个配置文件

        override_profile中的配置会覆盖base_profile中的配置

        Args:
            base_profile: 基础配置
            override_profile: 覆盖配置

        Returns:
            合并后的配置
        """
        merged = base_profile

        # 合并维度配置
        for override_dim in override_profile.dimensions:
            base_dim = merged.get_dimension(override_dim.name)

            if base_dim:
                # 合并该维度下的评估标准
                for override_criteria in override_dim.criteria:
                    # 查找是否已存在同名标准
                    existing = None
                    for i, criteria in enumerate(base_dim.criteria):
                        if criteria.name == override_criteria.name:
                            existing = i
                            break

                    if existing is not None:
                        # 覆盖现有标准
                        base_dim.criteria[existing] = override_criteria
                    else:
                        # 添加新标准
                        base_dim.criteria.append(override_criteria)
            else:
                # 添加新维度
                merged.dimensions.append(override_dim)

        return merged

    def _validate_profile(self, profile: EvaluationProfile):
        """验证配置文件的有效性

        Args:
            profile: 要验证的配置

        Raises:
            ValueError: 配置无效时
        """
        # 检查基本字段
        if not profile.profile_name:
            raise ValueError("配置文件缺少 profile_name")

        if not profile.dimensions:
            raise ValueError("配置文件缺少评估维度定义")

        # 检查维度权重总和
        total_weight = sum(d.weight for d in profile.dimensions if d.enabled)
        if abs(total_weight - 1.0) > 0.01:
            logger.warning(f"维度权重总和不为1.0: {total_weight}，将自动归一化")

        # 验证每个维度
        for dim in profile.dimensions:
            self._validate_dimension(dim)

    def _validate_dimension(self, dimension: DimensionConfig):
        """验证维度配置

        Args:
            dimension: 维度配置

        Raises:
            ValueError: 维度配置无效时
        """
        if not dimension.name:
            raise ValueError("维度缺少 name")

        # 验证评估标准
        if not dimension.criteria:
            logger.warning(f"维度 '{dimension.name}' 没有定义任何评估标准")

        # 检查标准权重总和
        total_weight = sum(c.weight for c in dimension.criteria if c.enabled)
        if abs(total_weight - 1.0) > 0.01:
            logger.warning(f"维度 '{dimension.name}' 的标准权重总和不为1.0: {total_weight}")

        # 验证每个标准
        for criteria in dimension.criteria:
            self._validate_criteria(criteria, dimension.name)

    def _validate_criteria(self, criteria: EvaluationCriteria, dimension_name: str):
        """验证评估标准

        Args:
            criteria: 评估标准
            dimension_name: 所属维度名称

        Raises:
            ValueError: 标准配置无效时
        """
        if not criteria.name:
            raise ValueError(f"维度 '{dimension_name}' 中存在未命名的评估标准")

        # 验证评估方法
        valid_methods = ["keyword", "llm", "hybrid", "regex", "rule_based", "semantic_match", "exact_match", "confusion_matrix"]
        if criteria.method not in valid_methods:
            raise ValueError(
                f"标准 '{criteria.name}' 使用了无效的评估方法: {criteria.method}，"
                f"支持的方法: {valid_methods}"
            )

        # LLM方法需要prompt模板
        if criteria.method in ["llm", "hybrid"] and not criteria.llm_prompt_template:
            logger.warning(f"标准 '{criteria.name}' 使用LLM方法但缺少prompt模板")


class ConfigManager:
    """配置管理器 - 管理多个配置文件和配置切换"""

    def __init__(self, config_dir: Optional[str] = None):
        """初始化配置管理器

        Args:
            config_dir: 配置文件目录
        """
        self.loader = ConfigLoader(config_dir)
        self._current_profile: Optional[EvaluationProfile] = None
        self._profiles: Dict[str, EvaluationProfile] = {}

    def load_profile(self, profile_name: str,
                     config_path: Optional[str] = None) -> EvaluationProfile:
        """加载并激活配置文件

        Args:
            profile_name: 配置名称
            config_path: 配置文件路径

        Returns:
            加载的配置
        """
        profile = self.loader.load_profile(profile_name, config_path)
        self._profiles[profile_name] = profile
        self._current_profile = profile
        return profile

    def get_current_profile(self) -> Optional[EvaluationProfile]:
        """获取当前激活的配置"""
        return self._current_profile

    def set_current_profile(self, profile_name: str):
        """切换当前配置

        Args:
            profile_name: 配置名称
        """
        if profile_name not in self._profiles:
            raise ValueError(f"配置 '{profile_name}' 未加载")
        self._current_profile = self._profiles[profile_name]

    def get_profile(self, profile_name: str) -> Optional[EvaluationProfile]:
        """获取指定的配置（不切换当前配置）"""
        return self._profiles.get(profile_name)

    def list_profiles(self) -> List[str]:
        """列出所有已加载的配置"""
        return list(self._profiles.keys())

    def load_default_profile(self) -> EvaluationProfile:
        """加载默认配置文件"""
        return self.loader.load_default_profile()
