"""诊断协调器 - 复用现有main.py逻辑"""

import base64
import time
import threading
from typing import List, Dict, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from openai import OpenAI
from ..models.case import Case
from ..models.model import Model
from ..models.diagnosis import DiagnosisResult


class DiagnosisCoordinator:
    """诊断协调器 - 负责并发调用模型API"""

    def __init__(self, api_key: str, base_url: str = "https://api2.aigcbest.top/v1",
                 max_tokens: int = 4096):
        self.api_key = api_key
        self.base_url = base_url
        self.max_tokens = max_tokens
        self.lock = threading.Lock()

    def diagnose_batch(self, models: List[str], cases: List[Case], prompt: str,
                      image_callback: Callable[[str], str] = None) -> Dict[str, Dict[str, DiagnosisResult]]:
        """批量诊断（双层并发）

        Args:
            models: 模型名称列表
            cases: 案例列表
            prompt: 系统提示词
            image_callback: 图片编码回调函数

        Returns:
            {model_name: {case_id: DiagnosisResult}}
        """
        results_dict = defaultdict(dict)
        total_tasks = len(models) * len(cases)

        with ThreadPoolExecutor(max_workers=total_tasks) as executor:
            futures = {}
            for model in models:
                for case in cases:
                    future = executor.submit(
                        self._diagnose_single,
                        model, case, prompt, image_callback
                    )
                    futures[future] = (model, case.id)

            for future in as_completed(futures):
                model, case_id = futures[future]
                try:
                    result = future.result()
                    if result:
                        with self.lock:
                            results_dict[model][case_id] = result
                except Exception as e:
                    print(f"[{model}][{case_id}] ✗ 处理出错: {e}")

        return results_dict

    def _diagnose_single(self, model_name: str, case: Case, prompt: str,
                        image_callback: Callable[[str], str] = None) -> DiagnosisResult:
        """诊断单个案例"""
        case_start_time = time.time()

        # 创建客户端
        client = OpenAI(api_key=self.api_key, base_url=self.base_url)

        # 编码图片
        image_base64_list = []
        for img_path in case.image_paths:
            try:
                if image_callback:
                    b64 = image_callback(img_path)
                else:
                    with open(img_path, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode('utf-8')
                image_base64_list.append(b64)
            except Exception as e:
                print(f"[{model_name}][{case.id}] 图片编码失败: {e}")

        if not image_base64_list:
            raise ValueError(f"案例 {case.id} 没有有效的图片")

        # 构建消息
        content = [{"type": "text", "text": prompt}]
        for b64 in image_base64_list:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{b64}"}
            })

        # 调用API
        api_start = time.time()
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": content}],
            max_tokens=self.max_tokens
        )
        api_elapsed = time.time() - api_start

        # 创建结果
        diagnosis = DiagnosisResult(
            model=model_name,
            case_id=case.id,
            raw_output=response.choices[0].message.content
        )
        diagnosis.parse_output()

        case_elapsed = time.time() - case_start_time
        print(f"[{model_name}] ✓ {case.id} 完成! 耗时: {case_elapsed:.2f}秒 (API: {api_elapsed:.2f}秒)")

        return diagnosis
