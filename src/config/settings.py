"""配置设置模块"""

import os
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class EvaluationConfig:
    """评估配置"""
    # API配置
    api_base_url: str = "https://api2.aigcbest.top/v1"
    api_key: str = ""
    max_tokens: int = 4096
    timeout: int = 120
    max_retries: int = 3

    # 评估权重
    visual_weight: float = 0.25
    analysis_weight: float = 0.25
    diagnosis_weight: float = 0.25
    accuracy_weight: float = 0.25

    # 视觉评估子权重
    visual_completeness_weight: float = 0.3
    visual_accuracy_weight: float = 0.3
    visual_detail_weight: float = 0.2
    visual_reference_weight: float = 0.1
    visual_no_fabrication_weight: float = 0.1

    # 分析评估子权重
    analysis_logic_weight: float = 0.3
    analysis_evidence_weight: float = 0.25
    analysis_closure_weight: float = 0.25
    analysis_no_fabrication_weight: float = 0.2

    # 诊断评估子权重
    diagnosis_format_weight: float = 0.15
    diagnosis_fault_type_weight: float = 0.25
    diagnosis_severity_weight: float = 0.15
    diagnosis_suggestions_weight: float = 0.25
    diagnosis_uniqueness_weight: float = 0.1
    diagnosis_probability_weight: float = 0.1

    # 并发配置
    max_workers: int = 10

    # 输出配置
    output_dir: str = "workspace/output"
    generate_html: bool = True
    generate_visualization: bool = True

    # 路径配置
    model_list_file: str = "config/model_list.txt"
    prompt_file: str = "config/prompt.txt"
    images_dir: str = "workspace/images"
    ground_truth_dir: str = "workspace/data/ground_truth"


def get_config(base_dir: str = None) -> EvaluationConfig:
    """获取配置对象"""
    if base_dir:
        config_path = Path(base_dir) / "config" / "config.json"
        if config_path.exists():
            with open(config_path, "r") as f:
                data = json.load(f)
            return _dict_to_config(data)
    return EvaluationConfig()


def _dict_to_config(data: Dict[str, Any]) -> EvaluationConfig:
    """字典转配置对象"""
    config = EvaluationConfig()

    if "api" in data:
        api = data["api"]
        config.api_base_url = api.get("base_url", config.api_base_url)
        config.api_key = api.get("api_key", "")
        config.max_tokens = api.get("max_tokens", config.max_tokens)
        config.timeout = api.get("timeout", config.timeout)
        config.max_retries = api.get("max_retries", config.max_retries)

    if "weights" in data:
        weights = data["weights"]
        config.visual_weight = weights.get("visual", config.visual_weight)
        config.analysis_weight = weights.get("analysis", config.analysis_weight)
        config.diagnosis_weight = weights.get("diagnosis", config.diagnosis_weight)
        config.accuracy_weight = weights.get("accuracy", config.accuracy_weight)

    if "concurrency" in data:
        config.max_workers = data["concurrency"].get("max_workers", config.max_workers)

    if "output" in data:
        output = data["output"]
        config.output_dir = output.get("directory", config.output_dir)
        config.generate_html = output.get("generate_html", config.generate_html)
        config.generate_visualization = output.get("generate_visualization", config.generate_visualization)

    return config
