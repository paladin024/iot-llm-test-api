#!/usr/bin/env python3
"""
工业旋转机组故障诊断评估系统
"""

import sys
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# =============================================================================
# 配置区域
# =============================================================================

@dataclass
class EvaluationConfig:
    # =============================================================================
    # API配置
    # =============================================================================
    api_key: str = ""  # API密钥
    api_base_url: str = ""  # API基础URL
    max_tokens: int = 4096  # 最大token数
    timeout: int = 180  # API超时时间（秒）
    max_retries: int = 2  # 最大重试次数

    # =============================================================================
    # 待评估模型列表
    # =============================================================================
    models: Optional[List[str]] = None  # 模型名称列表，如 ["gpt-4o", "claude-3-5-sonnet"]

    # =============================================================================
    # 并发配置
    # =============================================================================
    max_workers: int = 5  # 案例并发数（每个模型同时处理的案例数）
    model_max_workers: int = 3  # 模型并发数（同时评估的模型数）

    # =============================================================================
    # 路径配置
    # =============================================================================
    config_file: str = "config/config.json"  # 配置文件路径（已弃用，保留用于向后兼容）
    model_list_file: str = "config/model_list.txt"  # 模型列表文件
    prompt_file: str = "config/prompt.txt"  # 提示词文件
    images_dir: str = "workspace/images"  # 测试案例图片目录
    ground_truth_dir: str = "workspace/data/ground_truth"  # 真值标注目录
    output_dir: str = "workspace/output"  # 输出目录
    knowledge_dir: Optional[str] = "config/knowledge"  # 知识库目录（None=禁用）

    # =============================================================================
    # 评估权重配置
    # =============================================================================
    # 维度权重（总和必须为1.0）
    visual_weight: float = 0.20  # 视觉评估权重
    analysis_weight: float = 0.20  # 分析评估权重
    diagnosis_weight: float = 0.20  # 诊断评估权重
    accuracy_weight: float = 0.20  # 准确性评估权重
    stability_weight: float = 0.20  # 稳定性评估权重（新增）

    # 视觉评估子权重
    visual_completeness_weight: float = 0.30
    visual_accuracy_weight: float = 0.30
    visual_detail_weight: float = 0.20
    visual_reference_weight: float = 0.10
    visual_no_fabrication_weight: float = 0.10

    # 分析评估子权重
    analysis_logic_weight: float = 0.30
    analysis_evidence_weight: float = 0.25
    analysis_closure_weight: float = 0.25
    analysis_no_fabrication_weight: float = 0.20

    # 诊断评估子权重
    diagnosis_format_weight: float = 0.15
    diagnosis_fault_type_weight: float = 0.25
    diagnosis_severity_weight: float = 0.15
    diagnosis_suggestions_weight: float = 0.25
    diagnosis_uniqueness_weight: float = 0.10
    diagnosis_probability_weight: float = 0.10

    # =============================================================================
    # 功能开关配置
    # =============================================================================
    verbose: bool = False  # 是否显示详细日志
    no_knowledge: bool = False  # 是否禁用知识库
    test_vision_first: bool = True  # 是否先测试模型视觉支持（避免浪费token）

    # =============================================================================
    # 重复调用配置（提高结果稳定性）
    # =============================================================================
    repeat_calls: int = 2  # 重复调用次数：1=不重复，2或3=启用重复调用
    # 注意：启用多次调用会增加API使用量和执行时间
    # - 1次: 快速评估，成本低
    # - 2次: 标准评估，平衡成本和稳定性
    # - 3次: 完整评估，最高稳定性

    # =============================================================================
    # 稳定性评估配置（影响总分）
    # =============================================================================
    enable_stability_evaluation: bool = True  # 是否启用稳定性评估
    stability_consistency_weight: float = 0.50  # 结论一致性权重
    stability_reproducibility_weight: float = 0.50  # 结果可重复性权重

    # =============================================================================
    # 时间评估配置（独立指标，不影响总分）
    # =============================================================================
    enable_time_evaluation: bool = True  # 是否启用时间评估
    time_target: float = 30.0  # 目标时间（秒），<=30秒得100分

    # =============================================================================
    # 通用评估框架配置
    # =============================================================================
    use_universal: bool = True  # 是否使用通用评估框架（支持多语言、语义匹配等）
    universal_config_path: Optional[str] = "config/universal_evaluation_config.yaml"  # 通用框架配置文件路径
    enable_semantic_match: bool = True  # 是否启用语义匹配（用于故障类型、特征等语义理解）
    enable_llm_evaluation: bool = True  # 是否启用LLM辅助评估（需要额外API调用，成本较高）

    # LLM评估器API配置（如果为None则使用主评估的API配置）
    # 注意：当前配置已优化为使用关键词和语义匹配，无需LLM调用
    llm_model: Optional[str] = "glm-4.7"  # LLM评估使用的模型（None=使用被评估模型）
    llm_api_key: Optional[str] = ""  # LLM评估专用API密钥（None=使用主api_key）
    llm_base_url: Optional[str] = ""  # LLM评估专用API地址（None=使用主api_base_url）
    llm_timeout: int = 180  # LLM评估超时时间（秒）
    llm_max_tokens: int = 5000  # LLM评估最大token数



# 默认配置实例 - 直接修改这里的值即可
CONFIG = EvaluationConfig()

# =============================================================================
# 程序入口
# =============================================================================

if __name__ == "__main__":
    # 设置环境变量
    if CONFIG.api_key:
        os.environ["OPENAI_API_KEY"] = CONFIG.api_key

    # 导入并运行评估
    from src.cli.main import run_evaluation

    sys.exit(run_evaluation(CONFIG))
