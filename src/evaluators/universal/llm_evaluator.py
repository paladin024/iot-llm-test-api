"""基于LLM的语义评估器

使用大语言模型进行语义级别的评估，支持多语言和复杂推理评估
"""

import os
import re
import json
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from openai import OpenAI

logger = logging.getLogger(__name__)


@dataclass
class LLMEvaluationResult:
    """LLM评估结果"""
    score: float  # 评分 0-100
    reasoning: str  # 评估理由
    raw_response: str  # 原始响应
    model: str  # 使用的模型
    tokens_used: int = 0  # 使用的token数


class LLMEvaluator:
    """基于LLM的评估器

    使用大语言模型对诊断结果进行语义级别的评估
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """初始化LLM评估器

        Args:
            config: LLM配置，包含：
                - model: 模型名称（默认: gpt-4o，None表示使用被评估模型）
                - api_key: LLM评估专用API密钥（None则使用main_api_key）
                - base_url: LLM评估专用API地址（None则使用main_base_url）
                - main_api_key: 主评估API密钥（作为fallback）
                - main_base_url: 主评估API地址（作为fallback）
                - timeout: 超时时间（默认30秒）
                - max_tokens: 最大token数（默认500）
                - temperature: 温度参数（默认0.3）
        """
        self.config = config or {}
        self.model = self.config.get("model")  # None表示使用被评估模型

        # API密钥：优先使用专用配置，否则使用主配置
        self.api_key = (
            self.config.get("api_key") or
            self.config.get("main_api_key") or
            os.environ.get("OPENAI_API_KEY")
        )

        # API地址：优先使用专用配置，否则使用主配置
        self.base_url = (
            self.config.get("base_url") or
            self.config.get("main_base_url") or
            ""
        )

        self.timeout = self.config.get("timeout", 30)
        self.max_tokens = self.config.get("max_tokens", 500)
        self.temperature = self.config.get("temperature", 0.3)
        self.fallback_to_keyword = self.config.get("fallback_to_keyword", True)

        # 初始化OpenAI客户端
        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        self.client = OpenAI(**client_kwargs)

        # 缓存
        self._cache: Dict[str, LLMEvaluationResult] = {}

    def evaluate(self, prompt_template: str, **kwargs) -> LLMEvaluationResult:
        """使用LLM进行评估

        Args:
            prompt_template: 提示词模板，支持 {key} 占位符
            **kwargs: 模板变量，如 diagnosis_text, ground_truth 等

        Returns:
            LLMEvaluationResult对象
        """
        # 检查缓存
        cache_key = self._get_cache_key(prompt_template, kwargs)
        if cache_key in self._cache:
            logger.debug(f"LLM评估缓存命中: {cache_key[:50]}...")
            return self._cache[cache_key]

        # 构造提示词
        prompt = self._build_prompt(prompt_template, kwargs)

        # 调用LLM
        try:
            result = self._call_llm(prompt)
            # 缓存结果
            self._cache[cache_key] = result
            return result

        except Exception as e:
            logger.error(f"LLM评估失败: {e}")
            if self.fallback_to_keyword:
                logger.warning("LLM评估失败，返回默认分数")
                return LLMEvaluationResult(
                    score=70.0,  # 默认分数
                    reasoning=f"LLM评估失败: {str(e)}",
                    raw_response="",
                    model=self.model
                )
            raise

    def _call_llm(self, prompt: str) -> LLMEvaluationResult:
        """调用LLM API

        Args:
            prompt: 完整的提示词

        Returns:
            LLMEvaluationResult对象
        """
        logger.debug(f"调用LLM: {self.model}, prompt长度: {len(prompt)}")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个专业的工业设备故障诊断评估专家。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            timeout=self.timeout
        )

        # 提取结果
        raw_response = response.choices[0].message.content
        tokens_used = response.usage.total_tokens if response.usage else 0

        # 解析评分
        score, reasoning = self._parse_response(raw_response)

        logger.debug(f"LLM评估完成: 分数={score}, tokens={tokens_used}")

        return LLMEvaluationResult(
            score=score,
            reasoning=reasoning,
            raw_response=raw_response,
            model=self.model,
            tokens_used=tokens_used
        )

    def _parse_response(self, response: str) -> tuple[float, str]:
        """解析LLM响应，提取分数和理由

        Args:
            response: LLM的原始响应

        Returns:
            (分数, 理由)元组
        """
        # 尝试提取分数
        score_patterns = [
            r'评分[：:]\s*(\d+(?:\.\d+)?)',
            r'score[：:]\s*(\d+(?:\.\d+)?)',
            r'分数[：:]\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*分',
            r'^\s*(\d+(?:\.\d+)?)\s*$',
        ]

        score = 70.0  # 默认分数
        for pattern in score_patterns:
            match = re.search(pattern, response, re.MULTILINE | re.IGNORECASE)
            if match:
                try:
                    score = float(match.group(1))
                    # 确保分数在0-100范围内
                    score = max(0, min(100, score))
                    break
                except (ValueError, IndexError):
                    continue

        # 提取理由（去除分数部分）
        reasoning = response
        for pattern in score_patterns:
            reasoning = re.sub(pattern, '', reasoning, flags=re.MULTILINE | re.IGNORECASE)
        reasoning = reasoning.strip()

        # 如果理由太长，截断
        if len(reasoning) > 500:
            reasoning = reasoning[:500] + "..."

        return score, reasoning

    def _build_prompt(self, template: str, variables: Dict[str, Any]) -> str:
        """构建完整的提示词

        Args:
            template: 提示词模板
            variables: 模板变量

        Returns:
            完整的提示词
        """
        # 处理None值
        safe_variables = {}
        for key, value in variables.items():
            if value is None:
                safe_variables[key] = "（未提供）"
            elif isinstance(value, list):
                safe_variables[key] = "\n".join(str(v) for v in value)
            else:
                safe_variables[key] = str(value)

        return template.format(**safe_variables)

    def _get_cache_key(self, template: str, variables: Dict[str, Any]) -> str:
        """生成缓存键

        Args:
            template: 提示词模板
            variables: 模板变量

        Returns:
            缓存键
        """
        import hashlib
        content = template + str(sorted(variables.items()))
        return hashlib.md5(content.encode()).hexdigest()

    def clear_cache(self):
        """清空缓存"""
        self._cache.clear()

    def batch_evaluate(self, prompts: List[tuple[str, Dict[str, Any]]]) -> List[LLMEvaluationResult]:
        """批量评估

        Args:
            prompts: (模板, 变量)列表

        Returns:
            评估结果列表
        """
        results = []
        for template, variables in prompts:
            try:
                result = self.evaluate(template, **variables)
                results.append(result)
            except Exception as e:
                logger.error(f"批量评估中的一项失败: {e}")
                results.append(LLMEvaluationResult(
                    score=0.0,
                    reasoning=f"评估失败: {str(e)}",
                    raw_response="",
                    model=self.model
                ))
        return results


class MultiCriteriaLLMEvaluator:
    """多标准LLM评估器

    一次性评估多个标准，提高效率
    """

    def __init__(self, llm_evaluator: LLMEvaluator):
        """初始化

        Args:
            llm_evaluator: LLM评估器实例
        """
        self.llm_evaluator = llm_evaluator

    def evaluate_multiple(self, criteria_configs: List[Dict[str, Any]],
                          **shared_variables) -> Dict[str, LLMEvaluationResult]:
        """一次性评估多个标准

        Args:
            criteria_configs: 标准配置列表，每个配置包含：
                - name: 标准名称
                - prompt_template: 提示词模板
                - weight: 权重
            **shared_variables: 共享的变量（如诊断文本、真值等）

        Returns:
            {标准名称: 评估结果}字典
        """
        # 构造组合提示词
        combined_prompt = self._build_combined_prompt(criteria_configs, shared_variables)

        # 调用LLM
        try:
            full_result = self.llm_evaluator._call_llm(combined_prompt)

            # 解析多个结果
            results = self._parse_multiple_results(full_result, criteria_configs)
            return results

        except Exception as e:
            logger.error(f"多标准LLM评估失败: {e}")
            # 返回默认结果
            return {
                config["name"]: LLMEvaluationResult(
                    score=70.0,
                    reasoning=f"评估失败: {str(e)}",
                    raw_response="",
                    model=self.llm_evaluator.model
                )
                for config in criteria_configs
            }

    def _build_combined_prompt(self, criteria_configs: List[Dict[str, Any]],
                               variables: Dict[str, Any]) -> str:
        """构造组合提示词"""
        criteria_prompts = []
        for i, config in enumerate(criteria_configs, 1):
            criteria_prompt = f"""
## 评估标准 {i}: {config.get('name', '')}

{config.get('prompt_template', '').format(**variables)}

请给出评分（0-100）和简要理由。
"""
            criteria_prompts.append(criteria_prompt)

        combined = f"""请对以下诊断结果进行多个维度的评估：

{chr(10).join(criteria_prompts)}

请按以下格式返回结果：

标准1名称: [评分] - [理由]
标准2名称: [评分] - [理由]
...
"""
        return combined

    def _parse_multiple_results(self, llm_result: LLMEvaluationResult,
                               criteria_configs: List[Dict[str, Any]]) -> Dict[str, LLMEvaluationResult]:
        """解析多标准评估结果"""
        results = {}
        response = llm_result.raw_response

        # 提取每个标准的结果
        for config in criteria_configs:
            name = config.get("name", "")
            # 尝试匹配 "标准名: 分数 - 理由" 格式
            pattern = rf"{re.escape(name)}[：:]\s*(\d+(?:\.\d+)?)\s*[-—]\s*(.+?)(?=\n\n|\n[A-Z]|$)"
            match = re.search(pattern, response, re.MULTILINE | re.DOTALL)

            if match:
                score = float(match.group(1))
                reasoning = match.group(2).strip()
            else:
                # 如果无法解析，使用整体结果
                score = llm_result.score
                reasoning = llm_result.reasoning

            results[name] = LLMEvaluationResult(
                score=score,
                reasoning=reasoning,
                raw_response=response,
                model=llm_result.model
            )

        return results
