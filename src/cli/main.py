"""CLI主入口 - 核心执行逻辑

此文件只包含核心执行逻辑，所有配置通过EvaluationConfig对象传入。
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.services import FileService, ConfigService
from src.models import Model, Case
from src.core import EvaluationEngine
from src.reports import ReportGenerator


def setup_logging(log_dir: Optional[str] = None, verbose: bool = False):
    """设置日志（仅控制台输出，不保存日志文件）"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def load_knowledge_base(knowledge_dir: str) -> str:
    """加载知识库文件夹中的所有JSON文件"""
    knowledge_path = Path(knowledge_dir)
    if not knowledge_path.exists():
        logging.warning(f"知识库目录不存在: {knowledge_dir}")
        return ""

    knowledge_parts = []
    json_files = sorted(knowledge_path.glob("*.json"))

    if not json_files:
        logging.warning(f"知识库目录中没有JSON文件: {knowledge_dir}")
        return ""

    logging.info(f"正在加载知识库，找到 {len(json_files)} 个文件")

    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                content = json_to_text(data)
                knowledge_parts.append(f"\n## 知识库文件: {json_file.name}\n{content}")
                logging.debug(f"已加载知识库文件: {json_file.name} ({len(content)} 字符)")
        except Exception as e:
            logging.error(f"加载知识库文件 {json_file.name} 失败: {e}")

    knowledge_text = "\n".join(knowledge_parts)
    logging.info(f"知识库加载完成，总长度: {len(knowledge_text)} 字符")
    return knowledge_text


def json_to_text(data, indent=0) -> str:
    """将JSON数据转换为可读文本"""
    prefix = "  " * indent

    if isinstance(data, dict):
        lines = []
        title = data.get('title') or data.get('name') or data.get('id') or ''
        if title:
            lines.append(f"{prefix}### {title}")

        description = data.get('description') or data.get('content') or ''
        if description:
            lines.append(f"{prefix}{description}")

        for key, value in data.items():
            if key not in ['title', 'name', 'id', 'description', 'content']:
                lines.append(f"{prefix}{key}:")
                if isinstance(value, (dict, list)):
                    lines.append(json_to_text(value, indent + 1))
                else:
                    lines.append(f"{prefix}  {value}")

        return "\n".join(lines)

    elif isinstance(data, list):
        lines = []
        for i, item in enumerate(data):
            if isinstance(item, (dict, list)):
                lines.append(json_to_text(item, indent))
            else:
                lines.append(f"{prefix}- {item}")
        return "\n".join(lines)

    else:
        return f"{prefix}{str(data)}"


def run_evaluation(config) -> int:
    """运行评估流程

    Args:
        config: EvaluationConfig配置对象

    Returns:
        退出码（0=成功，非0=失败）
    """
    print("=" * 60)
    print("工业旋转机组故障诊断评估系统")
    print("=" * 60)

    # 初始化服务
    file_service = FileService()
    config_service = ConfigService()

    # 加载配置文件（用于读取默认值）
    print("\n[1/8] 加载配置...")
    try:
        file_config = config_service.load_config(config.config_file)
    except Exception as e:
        print(f"错误: 无法加载配置文件 - {e}")
        return 1

    # 从config对象覆盖配置文件的值
    # API配置
    if config.api_key:
        file_config.api_key = config.api_key
    if config.api_base_url:
        file_config.api_base_url = config.api_base_url
    file_config.max_tokens = config.max_tokens
    file_config.timeout = config.timeout
    file_config.max_retries = config.max_retries

    # 并发配置
    file_config.max_workers = config.max_workers
    file_config.model_max_workers = config.model_max_workers

    # 路径配置
    if config.model_list_file:
        file_config.model_list_file = config.model_list_file
    if config.prompt_file:
        file_config.prompt_file = config.prompt_file
    if config.images_dir:
        file_config.images_dir = config.images_dir
    if config.ground_truth_dir:
        file_config.ground_truth_dir = config.ground_truth_dir
    if config.output_dir:
        file_config.output_dir = config.output_dir

    # 权重配置
    file_config.weights = {
        "visual": config.visual_weight,
        "analysis": config.analysis_weight,
        "diagnosis": config.diagnosis_weight,
        "accuracy": config.accuracy_weight,
    }
    file_config.visual_weights = {
        "completeness": config.visual_completeness_weight,
        "accuracy": config.visual_accuracy_weight,
        "detail": config.visual_detail_weight,
        "reference": config.visual_reference_weight,
        "no_fabrication": config.visual_no_fabrication_weight,
    }
    file_config.analysis_weights = {
        "logic": config.analysis_logic_weight,
        "evidence": config.analysis_evidence_weight,
        "closure": config.analysis_closure_weight,
        "no_fabrication": config.analysis_no_fabrication_weight,
    }
    file_config.diagnosis_weights = {
        "format": config.diagnosis_format_weight,
        "fault_type": config.diagnosis_fault_type_weight,
        "severity": config.diagnosis_severity_weight,
        "suggestions": config.diagnosis_suggestions_weight,
        "uniqueness": config.diagnosis_uniqueness_weight,
        "probability": config.diagnosis_probability_weight,
    }

    # 重复调用和稳定性评估配置
    file_config.repeat_calls = config.repeat_calls
    file_config.enable_stability_evaluation = config.enable_stability_evaluation
    file_config.stability_consistency_weight = config.stability_consistency_weight
    file_config.stability_reproducibility_weight = config.stability_reproducibility_weight
    file_config.test_vision_first = config.test_vision_first
    if config.knowledge_dir:
        file_config.knowledge_dir = config.knowledge_dir

    # 使用config对象的配置
    file_config = file_config

    # 从环境变量读取API密钥
    if not file_config.api_key:
        file_config.api_key = os.environ.get("OPENAI_API_KEY", "")

    if not file_config.api_key:
        print("错误: 请设置API密钥")
        return 1

    masked_key = f"{file_config.api_key[:8]}...{file_config.api_key[-4:]}" if len(file_config.api_key) > 12 else "***"
    print(f"    API密钥: {masked_key}")
    print(f"    API地址: {file_config.api_base_url}")

    # 确保输出目录存在（创建基于时间戳的报告文件夹）
    print("[2/8] 初始化输出目录...")
    report_dir = file_service.ensure_output_dirs(file_config.output_dir)
    print(f"    报告目录: {report_dir}")

    # 设置日志（不保存文件，仅控制台输出）
    logger = setup_logging(None, config.verbose)

    # 加载模型列表
    print("[3/8] 加载模型列表...")
    try:
        # 如果config中有模型列表，直接使用
        if config.models:
            models = [Model(name=m) for m in config.models]
        else:
            models = file_service.read_model_list(file_config.model_list_file)
        print(f"    找到 {len(models)} 个模型")
        for i, model in enumerate(models, 1):
            print(f"      {i}. {model.name}")
    except Exception as e:
        print(f"错误: 无法读取模型列表 - {e}")
        return 1

    print("[4/8] 加载提示词...")
    try:
        prompt = file_service.read_prompt(file_config.prompt_file)
        print(f"    提示词长度: {len(prompt)} 字符")
    except Exception as e:
        print(f"错误: 无法读取提示词 - {e}")
        return 1

    # 加载知识库
    knowledge_text = ""
    if config.no_knowledge:
        print("[5/8] 跳过知识库加载")
    elif config.knowledge_dir:
        print("[5/8] 加载知识库...")
        knowledge_text = load_knowledge_base(config.knowledge_dir)
        if knowledge_text:
            print(f"    知识库长度: {len(knowledge_text)} 字符")
            prompt = f"{prompt}\n\n# 知识库\n{knowledge_text}\n"
            print(f"    合并后提示词长度: {len(prompt)} 字符")
        else:
            print("    警告: 知识库为空")
    else:
        print("[5/8] 跳过知识库加载")

    print("[6/8] 扫描测试案例...")
    try:
        case_dirs = file_service.get_image_subdirectories(file_config.images_dir)
        print(f"    找到 {len(case_dirs)} 个案例")
        for i, case_name in enumerate(case_dirs, 1):
            print(f"      {i}. {case_name}")
    except Exception as e:
        print(f"错误: 无法扫描案例目录 - {e}")
        return 1

    # 创建案例对象
    cases = [Case.from_directory(case_dir, file_config.images_dir) for case_dir in case_dirs]

    # 检查真值标注
    print("[7/8] 检查真值标注...")
    missing_gt = []
    for case in cases:
        gt = file_service.load_ground_truth(case.id, file_config.ground_truth_dir)
        if gt is None:
            missing_gt.append(case.id)

    if missing_gt:
        print(f"    警告: 以下案例缺少真值标注:")
        for case_id in missing_gt:
            print(f"      - {case_id}")

    # 开始评估
    print("\n[8/8] 开始评估...")
    print("=" * 60)

    engine = EvaluationEngine(file_config)
    report_generator = ReportGenerator(file_service)

    results = []
    for model in models:
        try:
            print(f"\n正在评估模型: {model.name}")
            print("-" * 40)
            result = engine.evaluate_model(model, cases, prompt)
            results.append(result)

            # 生成单模型报告
            report_path = report_generator.generate_single_model_report(
                result, report_dir
            )
            print(f"✓ 报告已生成: {report_path}")

        except Exception as e:
            logger.error(f"评估模型 {model.name} 失败: {e}")
            print(f"✗ 评估失败: {e}")

    # 生成对比报告
    if len(results) > 1:
        print("\n生成对比报告...")
        comparison_path = report_generator.generate_comparison_report(
            results, report_dir
        )
        print(f"✓ 对比报告已生成: {comparison_path}")

    # 输出总结
    print("\n" + "=" * 60)
    print("评估完成!")
    print("=" * 60)
    print(f"总模型数: {len(results)}")
    print(f"案例总数: {len(cases)}")
    print(f"\n结果排名:")
    for i, result in enumerate(sorted(results, key=lambda r: r.total_score, reverse=True), 1):
        print(f"  {i}. {result.model}: {result.total_score:.2f} 分 "
              f"(视觉: {result.visual_score:.1f}, 分析: {result.analysis_score:.1f}, "
              f"诊断: {result.diagnosis_score:.1f}, 准确性: {result.accuracy_score:.1f})")
    print(f"\n报告保存位置: {report_dir}")
    print("=" * 60)

    return 0


# 保留原有的main函数用于命令行调用（兼容性）
def main():
    """命令行入口（兼容性保留）"""
    # 导入配置类
    from evaluate import EvaluationConfig

    # 创建默认配置
    config = EvaluationConfig()

    # 从环境变量读取API密钥
    if not config.api_key:
        config.api_key = os.environ.get("OPENAI_API_KEY", "")

    return run_evaluation(config)


if __name__ == "__main__":
    sys.exit(main() or 0)
