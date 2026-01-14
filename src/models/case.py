"""案例和真值标注数据模型"""

from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path
import json


@dataclass
class Case:
    """测试案例"""
    id: str
    name: str
    equipment_type: str
    image_dir: str
    image_paths: List[str] = field(default_factory=list)

    @classmethod
    def from_directory(cls, case_dir: str, base_images_dir: str = "images") -> "Case":
        """从目录创建案例"""
        case_path = Path(base_images_dir) / case_dir
        if not case_path.exists():
            raise ValueError(f"案例目录不存在: {case_path}")

        # 收集所有图片
        image_paths = []
        for ext in ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.webp"]:
            image_paths.extend([str(p) for p in case_path.glob(ext)])
        image_paths.sort()

        # 从名称推断设备类型
        equipment_type = "未知"
        if "汽轮机" in case_dir:
            equipment_type = "汽轮机"
        elif "压缩机" in case_dir:
            equipment_type = "离心压缩机"

        return cls(
            id=case_dir,
            name=case_dir,
            equipment_type=equipment_type,
            image_dir=str(case_path),
            image_paths=image_paths
        )


@dataclass
class GroundTruth:
    """真值标注"""
    case_id: str
    fault_type: str
    severity: str
    features: List[str] = field(default_factory=list)
    reasoning: str = ""

    @classmethod
    def from_file(cls, file_path: str) -> "GroundTruth":
        """从JSON文件加载真值标注"""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return cls(
            case_id=data.get("case_id", ""),
            fault_type=data.get("fault_type", ""),
            severity=data.get("severity", "中"),
            features=data.get("ground_truth_features", []),
            reasoning=data.get("diagnostic_reasoning", "")
        )

    @classmethod
    def from_dict(cls, data: dict) -> "GroundTruth":
        """从字典创建真值标注"""
        return cls(
            case_id=data.get("case_id", ""),
            fault_type=data.get("fault_type", ""),
            severity=data.get("severity", "中"),
            features=data.get("features", []),
            reasoning=data.get("reasoning", "")
        )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "case_id": self.case_id,
            "fault_type": self.fault_type,
            "severity": self.severity,
            "features": self.features,
            "reasoning": self.reasoning
        }

    def validate(self) -> bool:
        """验证真值标注的完整性"""
        return bool(
            self.case_id and
            self.fault_type and
            self.severity
        )
