"""时间评估器 - 评估诊断速度"""

import logging
from typing import Dict, Any
from .base import BaseEvaluator
from ..models.score import TimeScore


logger = logging.getLogger(__name__)


class TimeEvaluator(BaseEvaluator):
    """时间评估器 - 评估诊断速度

    评分标准：
    - <= 30秒: 100分
    - 30-60秒: 线性降分到50分
    - > 60秒: 线性降分到0分
    """

    def __init__(self, config: Dict[str, Any] = None):
        """初始化评估器

        Args:
            config: 配置字典，可包含:
                - target_time: float, 目标时间（秒），默认30
        """
        super().__init__(config)
        self.target_time = config.get("target_time", 30.0) if config else 30.0

    def evaluate(self, diagnosis, ground_truth) -> TimeScore:
        """
        评估诊断时间

        Args:
            diagnosis: DiagnosisResult对象（包含diagnosis_time字段）
            ground_truth: GroundTruth对象（本评估器不使用）

        Returns:
            TimeScore对象
        """
        score = TimeScore()

        if diagnosis.diagnosis_time <= 0:
            logger.warning(f"诊断时间无效: {diagnosis.diagnosis_time}，设置为0分")
            score.total = 0.0
            return score

        score.avg_time = diagnosis.diagnosis_time
        score.max_time = diagnosis.diagnosis_time
        score.min_time = diagnosis.diagnosis_time
        score.calculate_total(self.target_time)

        logger.info(f"时间评估: {diagnosis.diagnosis_time:.2f}秒 -> {score.total:.2f}分")

        return score

    def evaluate_batch(self, diagnoses, ground_truths) -> TimeScore:
        """
        批量评估诊断时间

        Args:
            diagnoses: DiagnosisResult列表
            ground_truths: GroundTruth列表（本评估器不使用）

        Returns:
            TimeScore对象
        """
        score = TimeScore()

        times = [d.diagnosis_time for d in diagnoses if d.diagnosis_time > 0]

        if not times:
            logger.warning("所有案例的诊断时间均为0或无效")
            score.total = 0.0
            return score

        score.avg_time = sum(times) / len(times)
        score.max_time = max(times)
        score.min_time = min(times)
        score.calculate_total(self.target_time)

        logger.info(f"批量时间评估: 平均={score.avg_time:.2f}秒, "
                   f"最小={score.min_time:.2f}秒, 最大={score.max_time:.2f}秒 -> "
                   f"总分={score.total:.2f}分")

        return score
