"""评估引擎核心类"""

import logging
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
from ..models.case import Case, GroundTruth
from ..models.model import Model
from ..models.diagnosis import DiagnosisResult
from ..models.evaluation import EvaluationResult, ErrorCase
from ..services.model_service import ModelService
from ..services.file_service import FileService
from ..services.config_service import EvaluationConfig
from ..services.result_aggregator import ResultAggregator
from ..evaluators import (
    VisualEvaluator, AnalysisEvaluator, DiagnosisEvaluator, AccuracyEvaluator
)
from ..models.score import VisualScore, AnalysisScore, DiagnosisScore, AccuracyScore, StabilityScore, TimeScore


class EvaluationEngine:
    """评估引擎核心类"""

    def __init__(self, config: EvaluationConfig):
        self.config = config
        self.file_service = FileService()
        self.model_service = ModelService(
            api_key=config.api_key,
            base_url=config.api_base_url,
            max_tokens=config.max_tokens,
            timeout=config.timeout
        )

        # 设置日志（必须在初始化评估器之前）
        self.logger = logging.getLogger(__name__)

        # 新增：结果汇总器（固定使用投票法）
        self.result_aggregator = ResultAggregator()

        # 初始化评估器
        evaluator_config = {
            # 通用框架配置
            "use_universal": getattr(config, "use_universal", True),
            "universal_config_path": getattr(config, "universal_config_path", None),
            "enable_semantic_match": getattr(config, "enable_semantic_match", True),
            "enable_llm": getattr(config, "enable_llm_evaluation", False),
            # LLM评估器配置
            "llm_config": {
                "enabled": getattr(config, "enable_llm_evaluation", False),
                "model": getattr(config, "llm_model", None),
                "api_key": getattr(config, "llm_api_key", None),
                "base_url": getattr(config, "llm_base_url", None),
                "timeout": getattr(config, "llm_timeout", 30),
                "max_tokens": getattr(config, "llm_max_tokens", 500),
                # 主API配置（作为fallback）
                "main_api_key": config.api_key,
                "main_base_url": config.api_base_url,
            },
            # 评估器权重配置
            "visual_weights": {
                "completeness": config.visual_completeness_weight,
                "accuracy": config.visual_accuracy_weight,
                "detail": config.visual_detail_weight,
                "reference": config.visual_reference_weight,
                "no_fabrication": config.visual_no_fabrication_weight,
            },
            "analysis_weights": {
                "logic": config.analysis_logic_weight,
                "evidence": config.analysis_evidence_weight,
                "closure": config.analysis_closure_weight,
                "no_fabrication": config.analysis_no_fabrication_weight,
            },
            "diagnosis_weights": {
                "format": config.diagnosis_format_weight,
                "fault_type": config.diagnosis_fault_type_weight,
                "severity": config.diagnosis_severity_weight,
                "suggestions": config.diagnosis_suggestions_weight,
                "uniqueness": config.diagnosis_uniqueness_weight,
                "probability": config.diagnosis_probability_weight,
            }
        }

        # 记录评估器配置信息
        llm_config = evaluator_config["llm_config"]
        self.logger.info(f"评估器配置: use_universal={evaluator_config['use_universal']}, "
                        f"enable_semantic_match={evaluator_config['enable_semantic_match']}, "
                        f"enable_llm={llm_config['enabled']}")
        if llm_config['enabled']:
            self.logger.info(f"LLM评估配置: model={llm_config['model'] or '使用被评估模型'}, "
                            f"api_key={'已配置' if llm_config['api_key'] else '使用主配置'}, "
                            f"base_url={'已配置' if llm_config['base_url'] else '使用主配置'}")

        self.visual_evaluator = VisualEvaluator(evaluator_config)
        self.analysis_evaluator = AnalysisEvaluator(evaluator_config)
        self.diagnosis_evaluator = DiagnosisEvaluator(evaluator_config)
        self.accuracy_evaluator = AccuracyEvaluator(evaluator_config)

        # 新增：稳定性评估器（影响总分）
        if getattr(config, 'enable_stability_evaluation', False):
            from ..evaluators.stability_evaluator import StabilityEvaluator
            stability_evaluator_config = {
                "stability_weights": {
                    "consistency": getattr(config, 'stability_consistency_weight', 0.5),
                    "reproducibility": getattr(config, 'stability_reproducibility_weight', 0.5)
                }
            }
            self.stability_evaluator = StabilityEvaluator(stability_evaluator_config)
            self.logger.info("稳定性评估器已启用（影响总分）")
        else:
            self.stability_evaluator = None

        # 新增：时间评估器
        if getattr(config, 'enable_time_evaluation', True):
            from ..evaluators.time_evaluator import TimeEvaluator
            time_evaluator_config = {
                "target_time": getattr(config, 'time_target', 30.0)
            }
            self.time_evaluator = TimeEvaluator(time_evaluator_config)
            self.logger.info(f"时间评估器已启用（目标时间: {time_evaluator_config['target_time']}秒）")
        else:
            self.time_evaluator = None

    def evaluate_model(self, model: Model, cases: List[Case], prompt: str) -> EvaluationResult:
        """评估单个模型

        Args:
            model: 模型配置
            cases: 案例列表
            prompt: 系统提示词

        Returns:
            评估结果
        """
        result = EvaluationResult(model=model.name, total_cases=len(cases))

        self.logger.info(f"开始评估模型: {model.name}")

        # 步骤1: 调用模型进行诊断
        diagnoses = self._diagnose_all_cases(model.name, cases, prompt)

        # 步骤2: 加载真值标注
        ground_truths = []
        for case in cases:
            gt = self.file_service.load_ground_truth(case.id)
            if gt:
                ground_truths.append(gt)
            else:
                self.logger.warning(f"案例 {case.id} 缺少真值标注")
                # 创建空真值
                ground_truths.append(GroundTruth(case_id=case.id, fault_type="", severity="中", features=[]))

        # 步骤3: 执行评估
        self._evaluate_all_cases(result, diagnoses, ground_truths)

        # 步骤4: 计算总分
        weights = {
            "visual": self.config.visual_weight,
            "analysis": self.config.analysis_weight,
            "diagnosis": self.config.diagnosis_weight,
            "accuracy": self.config.accuracy_weight
        }

        # 如果启用了稳定性评估，添加到权重中
        if self.stability_evaluator and hasattr(result, 'stability_score') and result.stability_score > 0:
            weights["stability"] = getattr(self.config, 'stability_weight', 0.20)

        result.calculate_total(weights)

        self.logger.info(f"模型 {model.name} 评估完成, 总分: {result.total_score:.2f}")

        return result

    def _diagnose_all_cases(self, model_name: str, cases: List[Case], prompt: str) -> List[DiagnosisResult]:
        """诊断所有案例

        保持与cases列表相同的顺序返回结果，以确保与ground_truths正确对应
        """
        diagnoses = []

        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # 使用字典存储 case_id 到 diagnosis 的映射
            future_to_case = {}
            for case in cases:
                future = executor.submit(self._diagnose_single_case, model_name, case, prompt)
                future_to_case[future] = case

            # 等待所有任务完成
            completed_futures = list(as_completed(future_to_case.keys()))

            # 按原始cases顺序构建结果
            case_to_diagnosis = {}
            for future in completed_futures:
                case = future_to_case[future]
                try:
                    diagnosis = future.result()
                    if diagnosis:
                        case_to_diagnosis[case.id] = diagnosis
                        self.logger.info(f"[{model_name}] {case.id} 诊断完成")
                except Exception as e:
                    self.logger.error(f"[{model_name}] {case.id} 诊断失败: {e}")

            # 按原始cases顺序返回结果
            for case in cases:
                if case.id in case_to_diagnosis:
                    diagnoses.append(case_to_diagnosis[case.id])

        return diagnoses

    def _diagnose_single_case(self, model_name: str, case: Case, prompt: str) -> DiagnosisResult:
        """诊断单个案例（支持多次调用）"""
        # 编码图片
        image_base64_list = []
        for img_path in case.image_paths:
            try:
                b64 = self.file_service.encode_image_to_base64(img_path)
                image_base64_list.append(b64)
            except Exception as e:
                self.logger.error(f"图片编码失败 {img_path}: {e}")

        if not image_base64_list:
            raise ValueError(f"案例 {case.id} 没有有效的图片")

        # 获取重复调用配置
        repeat_calls = getattr(self.config, 'repeat_calls', 1)

        if repeat_calls > 1:
            # 多次调用模式
            self.logger.info(f"案例 {case.id} 开始 {repeat_calls} 次重复调用")

            # 调用模型多次
            api_results = self.model_service.call_multiple_times(
                model_name, prompt, image_base64_list, repeat_calls
            )

            # 创建多个DiagnosisResult，保存诊断时间
            results = []
            total_time = 0.0
            for api_result in api_results:
                if api_result["success"]:
                    diagnosis = DiagnosisResult(
                        model=model_name,
                        case_id=case.id,
                        raw_output=api_result["response"]
                    )
                    diagnosis.diagnosis_time = api_result.get("time", 0.0)
                    total_time += diagnosis.diagnosis_time
                    diagnosis.parse_output()
                    results.append(diagnosis)
                else:
                    self.logger.warning(f"第 {api_result.get('attempt', '?')} 次调用失败: {api_result.get('error', 'Unknown')}")

            # 汇总结果
            if results:
                aggregated = self.result_aggregator.aggregate(results)
                # 保存总诊断时间（所有调用的总和）
                aggregated.diagnosis_time = total_time
                self.logger.info(f"案例 {case.id} 汇总完成，一致性分数: {aggregated.consistency_score:.2f}，总耗时: {total_time:.2f}秒")
                return aggregated
            else:
                # 所有调用都失败
                raise RuntimeError(f"案例 {case.id} 所有 {repeat_calls} 次调用均失败")
        else:
            # 单次调用模式（原有逻辑）
            api_result = self.model_service.call_with_retry(model_name, prompt, image_base64_list)

            if not api_result["success"]:
                raise RuntimeError(f"API调用失败: {api_result.get('error', 'Unknown error')}")

            diagnosis = DiagnosisResult(
                model=model_name,
                case_id=case.id,
                raw_output=api_result["response"]
            )
            diagnosis.diagnosis_time = api_result.get("time", 0.0)
            diagnosis.parse_output()
            self.logger.info(f"案例 {case.id} 诊断完成，耗时: {diagnosis.diagnosis_time:.2f}秒")
            return diagnosis

    def _evaluate_all_cases(self, result: EvaluationResult,
                           diagnoses: List[DiagnosisResult],
                           ground_truths: List[GroundTruth]):
        """评估所有案例"""
        visual_scores = []
        analysis_scores = []
        diagnosis_scores = []
        case_details = []

        for diagnosis, gt in zip(diagnoses, ground_truths):
            # 调试：输出诊断对象的graph_features内容
            self.logger.info(f"评估案例 {diagnosis.case_id}: graph_features长度={len(diagnosis.graph_features)}, causal_reasoning长度={len(diagnosis.causal_reasoning)}")

            # 各维度评估
            visual_score = self.visual_evaluator.evaluate(diagnosis, gt)
            analysis_score = self.analysis_evaluator.evaluate(diagnosis, gt)
            diagnosis_score = self.diagnosis_evaluator.evaluate(diagnosis, gt)

            visual_scores.append(visual_score.total)
            analysis_scores.append(analysis_score.total)
            diagnosis_scores.append(diagnosis_score.total)

            # 调试：输出评分
            self.logger.info(f"  视觉评分: {visual_score.total:.2f}, 分析评分: {analysis_score.total:.2f}")

            # 单案例准确性评估
            case_detail = self.accuracy_evaluator.evaluate_single(diagnosis, gt)
            case_detail.visual_score = visual_score.total
            case_detail.analysis_score = analysis_score.total
            case_detail.diagnosis_score = diagnosis_score.total
            case_detail.raw_diagnosis = diagnosis.raw_output  # 保存原始诊断输出

            # 新增：保存多次调用信息到 case_detail
            case_detail.repeat_calls = diagnosis.repeat_calls
            case_detail.raw_results = diagnosis.raw_results
            case_detail.consistency_score = diagnosis.consistency_score

            case_details.append(case_detail)

            # 收集错误案例
            if not case_detail.is_correct:
                result.error_cases.append(ErrorCase(
                    case_id=diagnosis.case_id,
                    error_type="diagnosis_mismatch",
                    expected=gt.fault_type,
                    actual=diagnosis.predicted_fault,
                    analysis=case_detail.error_message
                ))

        # 计算平均分
        result.visual_score = sum(visual_scores) / len(visual_scores) if visual_scores else 0
        result.analysis_score = sum(analysis_scores) / len(analysis_scores) if analysis_scores else 0
        result.diagnosis_score = sum(diagnosis_scores) / len(diagnosis_scores) if diagnosis_scores else 0

        # 计算PRF指标
        accuracy_score = self.accuracy_evaluator.evaluate_batch(diagnoses, ground_truths)
        result.accuracy_score = accuracy_score.f1_score * 100  # 转换为百分制
        result.accuracy_detail = accuracy_score

        # 新增：稳定性评估（影响总分）
        if self.stability_evaluator:
            stability_scores = []
            for diagnosis, gt in zip(diagnoses, ground_truths):
                score = self.stability_evaluator.evaluate(diagnosis, gt)
                stability_scores.append(score)

            # 计算平均稳定性分数
            if stability_scores:
                stability_detail = StabilityScore(
                    consistency=sum(s.consistency for s in stability_scores) / len(stability_scores),
                    reproducibility=sum(s.reproducibility for s in stability_scores) / len(stability_scores)
                )
                stability_detail.calculate_total()
                result.stability_detail = stability_detail
                result.stability_score = stability_detail.total
                self.logger.info(f"稳定性评估完成: {result.stability_score:.2f} 分（影响总分）")

        # 新增：时间评估
        if self.time_evaluator:
            time_score = self.time_evaluator.evaluate_batch(diagnoses, ground_truths)
            time_score.calculate_total(getattr(self.config, 'time_target', 30.0))
            result.time_score = time_score.total
            result.time_detail = time_score
            self.logger.info(f"时间评估完成: 平均 {time_score.avg_time:.2f}秒 -> {result.time_score:.2f} 分")

        # 保存详细评分（重新计算平均值）
        if visual_scores:
            # 收集所有评分对象
            all_visual_scores = [self.visual_evaluator.evaluate(d, g) for d, g in zip(diagnoses, ground_truths)]
            all_analysis_scores = [self.analysis_evaluator.evaluate(d, g) for d, g in zip(diagnoses, ground_truths)]
            all_diagnosis_scores = [self.diagnosis_evaluator.evaluate(d, g) for d, g in zip(diagnoses, ground_truths)]

            # 计算平均分
            result.visual_detail = VisualScore(
                completeness=sum(s.completeness for s in all_visual_scores) / len(all_visual_scores),
                accuracy=sum(s.accuracy for s in all_visual_scores) / len(all_visual_scores),
                detail=sum(s.detail for s in all_visual_scores) / len(all_visual_scores),
                reference=sum(s.reference for s in all_visual_scores) / len(all_visual_scores),
                no_fabrication=sum(s.no_fabrication for s in all_visual_scores) / len(all_visual_scores),
            )
            result.visual_detail.calculate_total()

            result.analysis_detail = AnalysisScore(
                logic=sum(s.logic for s in all_analysis_scores) / len(all_analysis_scores),
                evidence=sum(s.evidence for s in all_analysis_scores) / len(all_analysis_scores),
                closure=sum(s.closure for s in all_analysis_scores) / len(all_analysis_scores),
                no_fabrication=sum(s.no_fabrication for s in all_analysis_scores) / len(all_analysis_scores),
            )
            result.analysis_detail.calculate_total()

            result.diagnosis_detail = DiagnosisScore(
                format=sum(s.format for s in all_diagnosis_scores) / len(all_diagnosis_scores),
                fault_type=sum(s.fault_type for s in all_diagnosis_scores) / len(all_diagnosis_scores),
                severity=sum(s.severity for s in all_diagnosis_scores) / len(all_diagnosis_scores),
                suggestions=sum(s.suggestions for s in all_diagnosis_scores) / len(all_diagnosis_scores),
                uniqueness=sum(s.uniqueness for s in all_diagnosis_scores) / len(all_diagnosis_scores),
                probability=sum(s.probability for s in all_diagnosis_scores) / len(all_diagnosis_scores),
            )
            result.diagnosis_detail.calculate_total()

        result.case_details = case_details

    def evaluate_all_models(self, models: List[Model], cases: List[Case], prompt: str) -> List[EvaluationResult]:
        """评估所有模型（支持模型级别并发）

        Args:
            models: 模型列表
            cases: 案例列表
            prompt: 系统提示词

        Returns:
            评估结果列表
        """
        results = []

        # 使用模型级别并发（如果配置了模型并发数）
        model_max_workers = getattr(self.config, 'model_max_workers', 1)

        if model_max_workers > 1 and len(models) > 1:
            # 并发评估多个模型
            self.logger.info(f"使用模型级别并发评估，最大并发数: {model_max_workers}")

            with ThreadPoolExecutor(max_workers=model_max_workers) as executor:
                futures = {}
                for model in models:
                    future = executor.submit(self._evaluate_model_with_error_handling, model, cases, prompt)
                    futures[future] = model

                for future in as_completed(futures):
                    model = futures[future]
                    try:
                        result = future.result()
                        if result:
                            results.append(result)
                            self.logger.info(f"模型 {model.name} 评估完成")
                    except Exception as e:
                        self.logger.error(f"评估模型 {model.name} 失败: {e}")
        else:
            # 顺序评估模型（原始行为）
            self.logger.info("使用顺序评估模型")
            for model in models:
                try:
                    result = self._evaluate_model_with_error_handling(model, cases, prompt)
                    if result:
                        results.append(result)
                except Exception as e:
                    self.logger.error(f"评估模型 {model.name} 失败: {e}")

        return results

    def _evaluate_model_with_error_handling(self, model: Model, cases: List[Case], prompt: str) -> EvaluationResult:
        """带错误处理的模型评估包装方法"""
        try:
            return self.evaluate_model(model, cases, prompt)
        except Exception as e:
            self.logger.error(f"评估模型 {model.name} 时发生异常: {e}")
            # 返回一个包含错误信息的结果对象
            from datetime import datetime
            error_result = EvaluationResult(
                model=model.name,
                timestamp=datetime.now().isoformat(),
                total_cases=len(cases)
            )
            error_result.error_message = str(e)
            return error_result
