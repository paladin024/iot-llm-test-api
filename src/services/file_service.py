"""文件服务"""

import os
import base64
from pathlib import Path
from typing import List, Dict, Optional
from ..models.case import Case, GroundTruth
from ..models.model import Model


class FileService:
    """文件服务"""

    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent.parent.parent

    def read_prompt(self, prompt_file: str = "prompt.txt") -> str:
        """读取提示词文件"""
        prompt_path = self.base_dir / prompt_file
        if not prompt_path.exists():
            raise FileNotFoundError(f"提示词文件不存在: {prompt_path}")
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()

    def read_model_list(self, model_file: str = "model_list.txt") -> List[Model]:
        """读取模型列表"""
        model_path = self.base_dir / model_file
        if not model_path.exists():
            raise FileNotFoundError(f"模型列表文件不存在: {model_path}")

        models = []
        with open(model_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    models.append(Model.from_string(line))
        return models

    def get_image_subdirectories(self, images_dir: str = "images") -> List[str]:
        """获取images目录下的所有子文件夹"""
        images_path = self.base_dir / images_dir
        if not images_path.exists():
            raise FileNotFoundError(f"图片目录不存在: {images_path}")

        subdirs = []
        for item in sorted(images_path.iterdir()):
            if item.is_dir():
                subdirs.append(item.name)
        return subdirs

    def encode_image_to_base64(self, image_path: str) -> str:
        """将图片文件编码为base64"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def load_ground_truth(self, case_id: str, ground_truth_dir: str = "data/ground_truth") -> Optional[GroundTruth]:
        """加载真值标注"""
        gt_path = self.base_dir / ground_truth_dir / f"{case_id}.json"
        if not gt_path.exists():
            return None
        return GroundTruth.from_file(str(gt_path))

    def save_report(self, content: str, output_path: str) -> bool:
        """保存报告"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content)
        return True

    def ensure_output_dirs(self, output_dir: str = "output", timestamp: str = None) -> str:
        """确保输出目录存在，创建基于时间戳的执行文件夹

        Args:
            output_dir: 基础输出目录
            timestamp: 时间戳字符串，如果为None则使用当前时间

        Returns:
            报告输出目录路径
        """
        from datetime import datetime

        base_output = self.base_dir / output_dir

        # 如果没有提供时间戳，使用当前时间
        if timestamp is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 创建基于时间戳的报告目录
        report_dir = base_output / timestamp / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)

        return str(report_dir)
