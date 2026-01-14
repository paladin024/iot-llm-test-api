"""模型数据模型"""

from dataclasses import dataclass


@dataclass
class Model:
    """AI模型配置"""
    name: str
    alias: str = ""
    api_endpoint: str = "https://api2.aigcbest.top/v1"

    def __post_init__(self):
        if not self.alias:
            self.alias = self.name

    @classmethod
    def from_string(cls, model_str: str) -> "Model":
        """从字符串创建模型（支持别名格式: alias→model_name）"""
        if "→" in model_str:
            alias, name = model_str.split("→")
            return cls(name=name.strip(), alias=alias.strip())
        return cls(name=model_str.strip(), alias=model_str.strip())

    def __str__(self) -> str:
        return f"{self.alias} ({self.name})" if self.alias != self.name else self.name
