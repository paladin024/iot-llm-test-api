"""配置服务"""

import json
from pathlib import Path
from typing import Dict, Any
from dataclasses import dataclass, field


@dataclass
class EvaluationConfig:
    """评估配置"""
    # API配置
    api_base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    max_tokens: int = 4096
    timeout: int = 180
    max_retries: int = 2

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
    max_workers: int = 5           # 案例级别并发数（单个模型评估多个案例时的并发）
    model_max_workers: int = 1     # 模型级别并发数（多个模型同时评估时的并发，默认1=顺序执行）

    # 输出配置
    output_dir: str = "output"
    generate_html: bool = True
    generate_visualization: bool = True

    # 路径配置
    model_list_file: str = "model_list.txt"
    prompt_file: str = "prompt.txt"
    images_dir: str = "images"
    ground_truth_dir: str = "data/ground_truth"
    knowledge_dir: str = "knowledge"

    # ============ 重复调用配置 ============
    repeat_calls: int = 1  # 重复调用次数，1=不重复（默认），2或3=启用重复调用

    # ============ 稳定性评估配置（独立指标，不影响总分）============
    enable_stability_evaluation: bool = False  # 是否启用稳定性评估
    stability_consistency_weight: float = 0.50  # 结论一致性权重
    stability_reproducibility_weight: float = 0.50  # 结果可重复性权重

    # ============ 其他配置 ============
    test_vision_first: bool = True  # 是否先测试模型视觉支持

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "api": {
                "base_url": self.api_base_url,
                "api_key": "***",  # 隐藏密钥
                "max_tokens": self.max_tokens,
                "timeout": self.timeout,
                "max_retries": self.max_retries
            },
            "weights": {
                "visual": self.visual_weight,
                "analysis": self.analysis_weight,
                "diagnosis": self.diagnosis_weight,
                "accuracy": self.accuracy_weight
            },
            "concurrency": {
                "max_workers": self.max_workers,
                "model_max_workers": self.model_max_workers
            },
            "output": {
                "directory": self.output_dir,
                "generate_html": self.generate_html,
                "generate_visualization": self.generate_visualization
            }
        }


class ConfigService:
    """配置服务"""

    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent.parent.parent

    def load_config(self, config_file: str = "config.json") -> EvaluationConfig:
        """加载配置文件"""
        config_path = self.base_dir / config_file
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return self._dict_to_config(data)
        return EvaluationConfig()

    def save_config(self, config: EvaluationConfig, config_file: str = "config.json"):
        """保存配置文件"""
        config_path = self.base_dir / config_file
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config.to_dict(), f, indent=2, ensure_ascii=False)

    def _dict_to_config(self, data: Dict[str, Any]) -> EvaluationConfig:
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
            config.model_max_workers = data["concurrency"].get("model_max_workers", config.model_max_workers)

        if "output" in data:
            output = data["output"]
            config.output_dir = output.get("directory", config.output_dir)
            config.generate_html = output.get("generate_html", config.generate_html)
            config.generate_visualization = output.get("generate_visualization", config.generate_visualization)

        # 路径配置（支持顶层配置）
        config.model_list_file = data.get("model_list_file", config.model_list_file)
        config.prompt_file = data.get("prompt_file", config.prompt_file)
        config.images_dir = data.get("images_dir", config.images_dir)
        config.ground_truth_dir = data.get("ground_truth_dir", config.ground_truth_dir)
        config.output_dir = data.get("output_dir", config.output_dir)
        config.knowledge_dir = data.get("knowledge_dir", config.knowledge_dir)

        # 重复调用和稳定性评估配置
        config.repeat_calls = data.get("repeat_calls", config.repeat_calls)
        config.enable_stability_evaluation = data.get("enable_stability_evaluation", config.enable_stability_evaluation)
        config.stability_consistency_weight = data.get("stability_consistency_weight", config.stability_consistency_weight)
        config.stability_reproducibility_weight = data.get("stability_reproducibility_weight", config.stability_reproducibility_weight)
        config.test_vision_first = data.get("test_vision_first", config.test_vision_first)

        return config
