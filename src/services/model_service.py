"""模型服务 - 调用OpenAI兼容API"""

import time
import logging
from typing import List, Dict, Optional
from openai import OpenAI


logger = logging.getLogger(__name__)


class ModelService:
    """模型服务"""

    # 不支持视觉的模型列表（作为参考，实际以测试为准）
    NON_VISION_MODELS = {
        'glm-4', 'glm-4-plus', 'glm-4-air', 'glm-4-flash',
        'glm-3-turbo', 'glm-4v', 'glm-4.6v'
    }

    def __init__(self, api_key: str, base_url: str = "https://api2.aigcbest.top/v1",
                 max_tokens: int = 4096, timeout: int = 180):
        self.api_key = api_key
        self.base_url = base_url
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.client = OpenAI(api_key=api_key, base_url=base_url, max_retries=2)
        # 缓存已测试的模型视觉支持状态
        self._vision_support_cache: Dict[str, Optional[bool]] = {}

    def _check_model_compatibility(self, model: str) -> bool:
        """检查模型是否支持视觉功能（静态列表检查）"""
        # 提取模型基础名称（处理版本号后缀）
        base_model = model.lower().split('-')[0] + '-' + model.split('-')[1] if '-' in model else model.lower()

        # 检查是否在非视觉模型列表中
        for non_vision in self.NON_VISION_MODELS:
            if non_vision in model.lower():
                logger.warning(f"模型 {model} 可能不支持视觉功能（匹配到 {non_vision}）")
                return False
        return True

    def test_vision_support(self, model: str, sample_image_base64: str = None) -> Dict[str, any]:
        """测试模型是否支持视觉功能

        发送一个最小的测试请求来验证模型是否支持图片输入，
        避免在完整请求上浪费时间和token。

        Args:
            model: 模型名称
            sample_image_base64: 可选的测试图片base64编码，如果不提供则生成一个1x1像素的测试图片

        Returns:
            包含supports_vision、error、test_time、from_cache的字典
        """
        # 检查缓存
        if model in self._vision_support_cache:
            cached_result = self._vision_support_cache[model]
            if cached_result is not None:
                logger.info(f"模型 {model} 使用缓存结果: {'支持' if cached_result else '不支持'}")
                return {
                    "supports_vision": cached_result,
                    "from_cache": True
                }

        logger.info(f"开始测试模型 {model} 的视觉支持...")

        # 如果没有提供测试图片，生成一个最小的1x1像素白色PNG图片的base64
        if sample_image_base64 is None:
            # 1x1像素白色PNG的base64
            sample_image_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

        # 简化的测试提示词
        test_prompt = """请回复"OK"（这只是一个测试请求，验证图片功能是否正常）"""

        try:
            start_time = time.time()
            # 使用较短的timeout（10秒）
            response = self.client.chat.completions.create(
                model=model,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": test_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{sample_image_base64}"
                            }
                        }
                    ]
                }],
                max_tokens=10,  # 只需要很少的token
                timeout=10  # 10秒超时
            )
            elapsed_time = time.time() - start_time

            # 测试成功，模型支持视觉
            self._vision_support_cache[model] = True
            logger.info(f"模型 {model} 视觉测试通过，耗时: {elapsed_time:.2f}秒")

            return {
                "supports_vision": True,
                "test_response": response.choices[0].message.content if response.choices else "",
                "test_time": elapsed_time,
                "from_cache": False
            }

        except Exception as e:
            error_msg = str(e)
            elapsed_time = time.time() - start_time

            # 判断是否是视觉不支持导致的错误
            is_vision_error = any(keyword in error_msg.lower() for keyword in [
                "invalid_request_error",
                "unsupported",
                "invalid image",
                "image type",
                "vision",
                "multimodal"
            ])

            if is_vision_error or "400" in error_msg:
                self._vision_support_cache[model] = False
                logger.warning(f"模型 {model} 不支持视觉功能: {error_msg}")

                return {
                    "supports_vision": False,
                    "error": error_msg,
                    "test_time": elapsed_time,
                    "from_cache": False
                }
            else:
                # 其他错误（如超时、认证失败等），不缓存结果
                logger.error(f"模型 {model} 视觉测试出错（非视觉问题）: {error_msg}")

                return {
                    "supports_vision": None,  # 未知状态
                    "error": error_msg,
                    "test_time": elapsed_time,
                    "from_cache": False
                }

    def call_model(self, model: str, prompt: str, image_base64_list: List[str],
                   test_vision_first: bool = True) -> str:
        """调用模型进行图像分析

        Args:
            model: 模型名称
            prompt: 提示词
            image_base64_list: base64编码的图片列表
            test_vision_first: 是否先测试视觉支持（默认True）

        Returns:
            模型响应文本

        Raises:
            ValueError: 如果模型不支持视觉功能
            RuntimeError: 如果API调用失败
        """
        # 如果需要，先测试视觉支持
        if test_vision_first and image_base64_list:
            test_result = self.test_vision_support(model)
            if test_result["supports_vision"] is False:
                raise ValueError(f"模型 {model} 不支持视觉功能。测试错误: {test_result.get('error', '未知错误')}")
            elif test_result["supports_vision"] is None:
                # 测试失败（非视觉问题），但仍然尝试完整请求
                logger.warning(f"模型 {model} 视觉测试失败，仍尝试完整请求")

        # 构建消息内容
        content = [{"type": "text", "text": prompt}]

        # 添加所有图片
        for image_base64 in image_base64_list:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{image_base64}"
                }
            })

        try:
            logger.info(f"正在调用模型 {model}，图片数量: {len(image_base64_list)}")
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": content}],
                max_tokens=self.max_tokens,
                timeout=self.timeout
            )
            return response.choices[0].message.content
        except Exception as e:
            error_msg = str(e)
            # 识别特定错误类型
            if "timeout" in error_msg.lower():
                raise RuntimeError(f"API调用超时（{self.timeout}秒）: {error_msg}")
            elif "400" in error_msg or "invalid" in error_msg.lower():
                raise RuntimeError(f"模型 {model} 不支持此请求格式或参数: {error_msg}")
            elif "401" in error_msg:
                raise RuntimeError(f"API密钥无效或已过期: {error_msg}")
            elif "429" in error_msg:
                raise RuntimeError(f"API调用频率限制: {error_msg}")
            else:
                raise RuntimeError(f"API调用失败: {error_msg}")

    def call_with_retry(self, model: str, prompt: str, image_base64_list: List[str],
                       max_retries: int = 2) -> Dict[str, any]:
        """带重试的模型调用

        Args:
            model: 模型名称
            prompt: 提示词
            image_base64_list: base64编码的图片列表
            max_retries: 最大重试次数（默认2次，总共尝试3次）

        Returns:
            包含success、response/error、time、attempt的字典
        """
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                response_text = self.call_model(model, prompt, image_base64_list)
                elapsed_time = time.time() - start_time

                logger.info(f"模型 {model} 调用成功，耗时: {elapsed_time:.2f}秒")

                return {
                    "success": True,
                    "response": response_text,
                    "time": elapsed_time,
                    "attempt": attempt + 1
                }
            except Exception as e:
                last_error = e
                logger.warning(f"模型 {model} 第 {attempt + 1} 次尝试失败: {str(e)}")

                # 如果是模型不兼容错误，不重试
                if "不支持视觉功能" in str(e) or "不支持此请求格式" in str(e):
                    logger.error(f"模型 {model} 不兼容，停止重试")
                    break

                # 最后一次尝试失败则不等待
                if attempt < max_retries:
                    wait_time = min(2 ** attempt, 10)  # 指数退避，最多等待10秒
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)

        # 所有尝试都失败
        error_msg = f"模型 {model} 调用失败（尝试 {max_retries + 1} 次）: {str(last_error)}"
        logger.error(error_msg)

        return {
            "success": False,
            "error": str(last_error),
            "attempts": max_retries + 1
        }

    def call_multiple_times(self, model: str, prompt: str, image_base64_list: List[str],
                            repeat_calls: int = 1) -> List[Dict]:
        """重复调用模型多次

        Args:
            model: 模型名称
            prompt: 提示词
            image_base64_list: 图片base64列表
            repeat_calls: 重复调用次数

        Returns:
            调用结果列表，每个元素包含 {success, response, time, error, attempt}
        """
        if repeat_calls <= 1:
            # 只调用一次，直接使用 call_with_retry
            result = self.call_with_retry(model, prompt, image_base64_list)
            result["attempt"] = 1
            return [result]

        results = []
        logger.info(f"模型 {model} 开始重复调用 {repeat_calls} 次")

        # 优化：只测试一次视觉支持（在第一次调用前）
        vision_support = None
        if image_base64_list:
            test_result = self.test_vision_support(model)
            vision_support = test_result.get("supports_vision")
            if vision_support is False:
                # 模型不支持视觉，所有调用都会失败
                return [{
                    "success": False,
                    "error": f"模型 {model} 不支持视觉功能。测试错误: {test_result.get('error', '未知错误')}",
                    "attempt": 1
                }]
            elif vision_support is None:
                logger.warning(f"模型 {model} 视觉测试失败，仍尝试完整请求")

        # 执行多次调用（不再每次都测试视觉支持）
        for i in range(repeat_calls):
            logger.info(f"模型 {model} 第 {i + 1}/{repeat_calls} 次调用")

            # 使用内部的直接调用方法，跳过视觉测试
            result = self._call_model_direct(model, prompt, image_base64_list)
            result["attempt"] = i + 1
            results.append(result)

        # 统计成功次数
        success_count = sum(1 for r in results if r["success"])
        logger.info(f"模型 {model} 重复调用完成: 成功 {success_count}/{repeat_calls} 次")

        return results

    def _call_model_direct(self, model: str, prompt: str, image_base64_list: List[str], max_retries: int = 2) -> Dict:
        """直接调用模型（不测试视觉支持，带重试）

        Args:
            model: 模型名称
            prompt: 提示词
            image_base64_list: 图片base64列表
            max_retries: 最大重试次数

        Returns:
            包含 {success, response, time, error, attempt} 的字典
        """
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                response_text = self._call_model_no_test(model, prompt, image_base64_list)
                elapsed_time = time.time() - start_time

                logger.info(f"模型 {model} 调用成功，耗时: {elapsed_time:.2f}秒")

                return {
                    "success": True,
                    "response": response_text,
                    "time": elapsed_time,
                    "attempt": attempt + 1
                }
            except Exception as e:
                last_error = e
                logger.warning(f"模型 {model} 第 {attempt + 1} 次尝试失败: {str(e)}")

                # 如果是模型不兼容错误，不重试
                if "不支持此请求格式" in str(e) or "不支持视觉功能" in str(e):
                    logger.error(f"模型 {model} 不兼容，停止重试")
                    break

                # 最后一次尝试失败则不等待
                if attempt < max_retries:
                    wait_time = min(2 ** attempt, 10)  # 指数退避，最多等待10秒
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)

        # 所有尝试都失败
        return {
            "success": False,
            "error": str(last_error),
            "attempts": max_retries + 1
        }

    def _call_model_no_test(self, model: str, prompt: str, image_base64_list: List[str]) -> str:
        """调用模型进行图像分析（不测试视觉支持）

        Args:
            model: 模型名称
            prompt: 提示词
            image_base64_list: base64编码的图片列表

        Returns:
            模型响应文本

        Raises:
            RuntimeError: 如果API调用失败
        """
        # 构建消息内容
        content = [{"type": "text", "text": prompt}]

        # 添加所有图片
        for image_base64 in image_base64_list:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{image_base64}"
                }
            })

        try:
            logger.info(f"正在调用模型 {model}，图片数量: {len(image_base64_list)}")
            response = self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": content}],
                max_tokens=self.max_tokens,
                timeout=self.timeout
            )
            return response.choices[0].message.content
        except Exception as e:
            error_msg = str(e)
            # 识别特定错误类型
            if "timeout" in error_msg.lower():
                raise RuntimeError(f"API调用超时（{self.timeout}秒）: {error_msg}")
            elif "400" in error_msg or "invalid" in error_msg.lower():
                raise RuntimeError(f"模型 {model} 不支持此请求格式或参数: {error_msg}")
            elif "401" in error_msg:
                raise RuntimeError(f"API密钥无效或已过期: {error_msg}")
            elif "429" in error_msg:
                raise RuntimeError(f"API调用频率限制: {error_msg}")
            else:
                raise RuntimeError(f"API调用失败: {error_msg}")
