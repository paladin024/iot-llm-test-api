#!/usr/bin/env python3
"""
真值标注自动生成工具 v3.0
基于AI视觉分析和知识库自动生成故障诊断真值标注文件

功能特性（v3.0新增）：
- ✅ Excel导入（反向导入）- 从Excel导入标注数据
- ✅ 多模型对比生成 - 使用多个模型生成并选择最佳结果
- ✅ 标注模板功能 - 预定义模板快速填充
- ✅ 批量导入外部数据 - 从CSV/JSON导入外部标注
- ✅ 标注质量自动评分 - 自动评估标注质量
- ✅ 版本控制 - 保存和管理标注历史版本

原有功能（v2.0）：
- 自动生成真值标注
- 增量更新（只生成新案例）
- 批量修改已有标注
- 交互式人工审核界面
- 导出为Excel格式
"""

import os
import json
import sys
import base64
import argparse
import hashlib
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from difflib import SequenceMatcher

try:
    from openai import OpenAI
except ImportError:
    print("错误: 需要安装 openai 库")
    print("请运行: pip install openai")
    sys.exit(1)

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    print("警告: 未安装 pandas 库，Excel导入/导出功能将不可用")
    print("安装命令: pip install pandas openpyxl")


# ============================================================================
# 标注质量评分器
# ============================================================================

class AnnotationQualityScorer:
    """标注质量自动评分器"""

    def __init__(self):
        self.weights = {
            'completeness': 0.25,  # 完整性
            'consistency': 0.25,   # 一致性
            'specificity': 0.25,   # 具体性
            'validity': 0.25       # 有效性
        }

    def score(self, annotation: Dict[str, Any]) -> Dict[str, Any]:
        """
        对标注进行质量评分

        Args:
            annotation: 标注数据

        Returns:
            评分结果字典
        """
        scores = {
            'completeness': self._score_completeness(annotation),
            'consistency': self._score_consistency(annotation),
            'specificity': self._score_specificity(annotation),
            'validity': self._score_validity(annotation)
        }

        # 计算加权总分
        total = sum(scores[k] * self.weights[k] for k in scores)
        scores['total'] = total

        # 评级
        if total >= 90:
            scores['grade'] = 'A'
            scores['grade_desc'] = '优秀'
        elif total >= 80:
            scores['grade'] = 'B'
            scores['grade_desc'] = '良好'
        elif total >= 70:
            scores['grade'] = 'C'
            scores['grade_desc'] = '一般'
        elif total >= 60:
            scores['grade'] = 'D'
            scores['grade_desc'] = '较差'
        else:
            scores['grade'] = 'F'
            scores['grade_desc'] = '差'

        return scores

    def _score_completeness(self, annotation: Dict) -> float:
        """评分：完整性 (0-100)"""
        score = 0.0

        # 必填字段检查
        required_fields = ['case_id', 'fault_type', 'severity', 'ground_truth_features',
                          'diagnostic_reasoning', 'suggestions']

        for field in required_fields:
            if field in annotation and annotation[field]:
                if isinstance(annotation[field], list) and len(annotation[field]) > 0:
                    score += 100 / len(required_fields)
                elif isinstance(annotation[field], str) and len(annotation[field]) > 10:
                    score += 100 / len(required_fields)
                elif field == 'ground_truth_features' and len(annotation.get('ground_truth_features', [])) >= 3:
                    score += 100 / len(required_fields)

        return score

    def _score_consistency(self, annotation: Dict) -> float:
        """评分：一致性 (0-100)"""
        score = 100.0

        # 检查故障类型一致性
        case_id = annotation.get('case_id', '')
        fault_type = annotation.get('fault_type', '')

        if '-' in case_id and fault_type:
            # 从案例ID中提取故障类型
            parts = case_id.split('-')
            if len(parts) >= 3:
                expected_fault = parts[2]
                # 计算相似度
                similarity = SequenceMatcher(None, expected_fault, fault_type).ratio()
                score = score * similarity

        return score

    def _score_specificity(self, annotation: Dict) -> float:
        """评分：具体性 (0-100)"""
        score = 0.0

        # 检查特征的具体程度
        features = annotation.get('ground_truth_features', [])
        if features:
            # 计算平均特征长度（具体性指标）
            avg_length = sum(len(f) for f in features) / len(features)
            score = min(100, avg_length * 2)  # 50字符以上得满分

        # 检查诊断推理的具体性
        reasoning = annotation.get('diagnostic_reasoning', '')
        if reasoning:
            score = (score + min(100, len(reasoning) / 5)) / 2

        return score

    def _score_validity(self, annotation: Dict) -> float:
        """评分：有效性 (0-100)"""
        score = 100.0

        # 检查严重程度是否有效
        severity = annotation.get('severity', '')
        if severity not in ['低', '中', '高', '轻微', '中等', '严重']:
            score -= 30

        # 检查建议措施是否合理
        suggestions = annotation.get('suggestions', [])
        if not suggestions or len(suggestions) < 2:
            score -= 20

        # 检查特征数量
        features = annotation.get('ground_truth_features', [])
        if len(features) < 3:
            score -= 20

        return max(0, score)


# ============================================================================
# 标注模板管理器
# ============================================================================

class AnnotationTemplateManager:
    """标注模板管理器"""

    def __init__(self, template_dir: str = "config/templates"):
        self.template_dir = Path(template_dir)
        self.template_dir.mkdir(parents=True, exist_ok=True)
        self.templates = self._load_templates()

    def _load_templates(self) -> Dict[str, Dict]:
        """加载所有模板"""
        templates = {}

        for template_file in self.template_dir.glob("*.json"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    template = json.load(f)
                    template_name = template.get('name', template_file.stem)
                    templates[template_name] = template
            except Exception as e:
                print(f"警告: 加载模板失败 {template_file}: {e}")

        return templates

    def list_templates(self) -> List[str]:
        """列出所有可用模板"""
        return list(self.templates.keys())

    def get_template(self, name: str) -> Optional[Dict]:
        """获取指定模板"""
        return self.templates.get(name)

    def apply_template(self, case_info: Dict, template_name: str) -> Optional[Dict]:
        """应用模板到案例"""
        template = self.get_template(template_name)
        if not template:
            return None

        # 复制模板
        result = template.copy()

        # 填充案例特定信息
        result['case_id'] = case_info.get('case_id', '')
        if 'fault_type' not in result or not result['fault_type']:
            result['fault_type'] = case_info.get('fault', '')

        result['applied_template'] = template_name
        result['applied_at'] = datetime.now().isoformat()

        return result

    def save_template(self, name: str, template: Dict) -> bool:
        """保存新模板"""
        try:
            template_file = self.template_dir / f"{name}.json"
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(template, f, ensure_ascii=False, indent=2)

            self.templates[name] = template
            return True
        except Exception as e:
            print(f"错误: 保存模板失败 - {e}")
            return False

    def create_default_templates(self) -> None:
        """创建默认模板"""
        default_templates = {
            "汽轮机-通用": {
                "name": "汽轮机-通用",
                "description": "汽轮机通用标注模板",
                "fault_type": "",
                "severity": "中",
                "ground_truth_features": [
                    "振动通频值存在异常波动",
                    "1X/2X频谱分量幅值增大",
                    "相位特征需要进一步分析"
                ],
                "diagnostic_reasoning": "根据振动频谱图分析，汽轮机运行状态存在异常。需要结合历史数据和运行工况进行综合判断。",
                "suggestions": [
                    "建议加强振动监测",
                    "检查轴系对中情况",
                    "关注润滑油状态"
                ]
            },
            "压缩机-通用": {
                "name": "压缩机-通用",
                "description": "压缩机通用标注模板",
                "fault_type": "",
                "severity": "中",
                "ground_truth_features": [
                    "振动幅值超出正常范围",
                    "频谱中存在明显的高频分量",
                    "轴心轨迹呈现异常形状"
                ],
                "diagnostic_reasoning": "压缩机振动信号显示存在机械故障迹象，需要结合运行参数进行详细分析。",
                "suggestions": [
                    "检查叶片完整性",
                    "检查轴承磨损情况",
                    "分析气流脉动影响"
                ]
            }
        }

        for name, template in default_templates.items():
            if name not in self.templates:
                self.save_template(name, template)
                print(f"  创建默认模板: {name}")


# ============================================================================
# 版本控制管理器
# ============================================================================

class AnnotationVersionManager:
    """标注版本控制管理器"""

    def __init__(self, output_dir: str = "workspace/data/ground_truth"):
        self.output_dir = Path(output_dir)
        self.version_dir = self.output_dir / ".versions"
        self.version_dir.mkdir(parents=True, exist_ok=True)

    def _get_version_path(self, case_id: str, version: int) -> Path:
        """获取版本文件路径"""
        return self.version_dir / f"{case_id}_v{version}.json"

    def _get_current_version(self, case_id: str) -> int:
        """获取当前版本号"""
        version_file = self.version_dir / f"{case_id}_version.txt"
        if version_file.exists():
            with open(version_file, 'r') as f:
                return int(f.read().strip())
        return 0

    def _set_current_version(self, case_id: str, version: int) -> None:
        """设置当前版本号"""
        version_file = self.version_dir / f"{case_id}_version.txt"
        with open(version_file, 'w') as f:
            f.write(str(version))

    def save_version(self, annotation: Dict) -> int:
        """保存新版本"""
        case_id = annotation.get('case_id', '')
        if not case_id:
            return 0

        current_version = self._get_current_version(case_id)
        new_version = current_version + 1

        # 保存版本
        version_path = self._get_version_path(case_id, new_version)
        annotation_copy = annotation.copy()
        annotation_copy['version'] = new_version
        annotation_copy['versioned_at'] = datetime.now().isoformat()

        with open(version_path, 'w', encoding='utf-8') as f:
            json.dump(annotation_copy, f, ensure_ascii=False, indent=2)

        # 更新当前版本
        self._set_current_version(case_id, new_version)

        return new_version

    def list_versions(self, case_id: str) -> List[Dict]:
        """列出所有版本"""
        versions = []
        current_version = self._get_current_version(case_id)

        for v in range(1, current_version + 1):
            version_path = self._get_version_path(case_id, v)
            if version_path.exists():
                with open(version_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    versions.append({
                        'version': v,
                        'created_at': data.get('versioned_at', ''),
                        'is_current': v == current_version
                    })

        return versions

    def restore_version(self, case_id: str, version: int) -> Optional[Dict]:
        """恢复指定版本"""
        version_path = self._get_version_path(case_id, version)
        if not version_path.exists():
            return None

        with open(version_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 移除版本相关字段
        data.pop('version', None)
        data.pop('versioned_at', None)
        data['restored_from_version'] = version
        data['restored_at'] = datetime.now().isoformat()

        return data

    def get_version_diff(self, case_id: str, version1: int, version2: int) -> Dict:
        """比较两个版本的差异"""
        v1_data = self._restore_version(case_id, version1)
        v2_data = self._restore_version(case_id, version2)

        if not v1_data or not v2_data:
            return {}

        return {
            'fault_type_changed': v1_data.get('fault_type') != v2_data.get('fault_type'),
            'severity_changed': v1_data.get('severity') != v2_data.get('severity'),
            'features_count_diff': len(v2_data.get('ground_truth_features', [])) - len(v1_data.get('ground_truth_features', [])),
            'suggestions_count_diff': len(v2_data.get('suggestions', [])) - len(v1_data.get('suggestions', []))
        }


# ============================================================================
# 真值标注生成器
# ============================================================================

class GroundTruthGenerator:
    """真值标注生成器"""

    def __init__(self, api_key: str, base_url: str = "https://api2.aigcbest.top/v1", model: str = "gpt-4o"):
        """
        初始化生成器

        Args:
            api_key: API密钥
            base_url: API基础URL
            model: 使用的模型名称
        """
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.knowledge_base = self._load_knowledge_base()

        # 新增组件
        self.scorer = AnnotationQualityScorer()
        self.template_manager = AnnotationTemplateManager()
        self.version_manager = AnnotationVersionManager()

    def _load_knowledge_base(self) -> Dict[str, Any]:
        """加载知识库"""
        knowledge_dir = Path("config/knowledge")
        knowledge_data = {}

        if not knowledge_dir.exists():
            print(f"警告: 知识库目录不存在: {knowledge_dir}")
            return knowledge_data

        for json_file in sorted(knowledge_dir.glob("*.json")):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list) and len(data) > 0:
                        # 使用第一个元素的name作为key
                        key = data[0].get("name", json_file.stem)
                        knowledge_data[key] = data
                    elif isinstance(data, dict) and "name" in data:
                        knowledge_data[data["name"]] = [data]
                    else:
                        knowledge_data[json_file.stem] = data
            except Exception as e:
                print(f"警告: 加载知识库文件失败 {json_file}: {e}")

        print(f"已加载 {len(knowledge_data)} 个知识库文件")
        return knowledge_data

    def _encode_image(self, image_path: str) -> str:
        """将图片编码为base64"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def _parse_case_name(self, case_dir_name: str) -> Dict[str, str]:
        """
        解析案例目录名称

        示例: "案例1-汽轮机-汽封摩擦" -> {"case_id": "案例1-汽轮机-汽封摩擦", "equipment": "汽轮机", "fault": "汽封摩擦"}
        """
        parts = case_dir_name.split('-')
        if len(parts) >= 3:
            return {
                "case_id": case_dir_name,
                "equipment": parts[1],
                "fault": parts[2]
            }
        return {
            "case_id": case_dir_name,
            "equipment": "未知",
            "fault": "未知"
        }

    def _build_prompt(self, case_info: Dict[str, str], images: List[str], knowledge_context: str, existing_data: Optional[Dict] = None) -> str:
        """构建AI分析提示词"""
        if existing_data:
            # 修改模式
            prompt = f"""你是一个工业旋转机械故障诊断专家。请根据用户要求修改以下故障诊断真值标注。

## 案例信息
- 案例ID: {case_info['case_id']}
- 设备类型: {case_info['equipment']}
- 故障类型: {case_info['fault']}

## 当前标注内容
```json
{json.dumps(existing_data, ensure_ascii=False, indent=2)}
```

## 知识库参考
{knowledge_context}

## 修改要求
请根据用户要求修改标注内容，并返回完整的JSON格式。

请只输出JSON，不要包含其他解释文字。
"""
        else:
            # 生成模式
            prompt = f"""你是一个工业旋转机械故障诊断专家。请分析以下振动频谱图像，生成专业的故障诊断真值标注。

## 案例信息
- 案例ID: {case_info['case_id']}
- 设备类型: {case_info['equipment']}
- 故障类型: {case_info['fault']}

## 知识库参考
{knowledge_context}

## 分析要求
请仔细观察振动频谱图，提取以下信息：
1. 故障特征提取 (ground_truth_features)
2. 故障严重程度判断 (severity)
3. 诊断推理 (diagnostic_reasoning)
4. 建议措施 (suggestions)

请严格按照以下JSON格式输出：
{{
  "case_id": "{case_info['case_id']}",
  "fault_type": "{case_info['fault']}",
  "severity": "低/中/高",
  "ground_truth_features": ["特征1", "特征2", ...],
  "diagnostic_reasoning": "详细的诊断推理过程",
  "suggestions": ["建议1", "建议2"]
}}

请只输出JSON，不要包含其他解释文字。
"""
        return prompt

    def _get_knowledge_context(self, equipment: str, fault: str) -> str:
        """获取相关的知识库上下文"""
        context_parts = []

        for key, data in self.knowledge_base.items():
            if equipment in key:
                if isinstance(data, list):
                    relevant_items = []
                    for item in data:
                        fault_subclass = item.get("故障子类", "")
                        fault_class = item.get("故障大类", "")

                        if fault in fault_subclass or fault in fault_class:
                            features = item.get("原子特征列表", [])
                            feature_desc = []
                            for f in features[:3]:
                                phenomenon = f.get("故障现象", "")
                                graph_type = f.get("图谱类型", "")
                                observation = f.get("观察值", "")
                                if phenomenon or observation:
                                    feature_desc.append(f"- {phenomenon} ({graph_type}): {observation}")

                            if feature_desc:
                                relevant_items.append(f"**{fault_subclass}**:\n" + "\n".join(feature_desc))

                            repair_suggestions = item.get("对策建议-检修", [])
                            run_suggestions = item.get("对策建议-运行", [])
                            if repair_suggestions or run_suggestions:
                                sug_text = f"\n建议措施: {', '.join(repair_suggestions[:2])}"
                                if run_suggestions:
                                    sug_text += f"; {', '.join(run_suggestions[:2])}"
                                relevant_items.append(sug_text)

                    if relevant_items:
                        context_parts.append(f"### {key}\n" + "\n\n".join(relevant_items[:2]))

        if context_parts:
            return "\n\n".join(context_parts)
        return "暂无相关知识库信息"

    def analyze_case(self, case_dir: Path, existing_data: Optional[Dict] = None, modify_instruction: str = "") -> Optional[Dict[str, Any]]:
        """分析单个案例目录"""
        case_info = self._parse_case_name(case_dir.name)
        print(f"\n分析案例: {case_info['case_id']}")
        print(f"  设备类型: {case_info['equipment']}")
        print(f"  故障类型: {case_info['fault']}")

        # 获取图片列表
        image_files = list(case_dir.glob("*.png")) + list(case_dir.glob("*.jpg")) + list(case_dir.glob("*.jpeg"))
        if not image_files:
            print(f"  警告: 未找到图片文件")
            return None

        print(f"  找到 {len(image_files)} 张图片")

        # 编码图片
        base64_images = [self._encode_image(str(img)) for img in image_files]

        # 构建消息
        knowledge_context = self._get_knowledge_context(case_info['equipment'], case_info['fault'])

        if existing_data and modify_instruction:
            prompt = self._build_prompt(case_info, [str(img) for img in image_files], knowledge_context, existing_data)
            prompt = f"{modify_instruction}\n\n{prompt}"
        else:
            prompt = self._build_prompt(case_info, [str(img) for img in image_files], knowledge_context)

        # 准备API请求内容
        content = [{"type": "text", "text": prompt}]
        for base64_img in base64_images:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{base64_img}"
                }
            })

        try:
            print(f"  调用AI分析...")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": content}],
                max_tokens=3000,
                temperature=0.3
            )

            result_text = response.choices[0].message.content.strip()
            print(f"  AI响应完成")

            # 尝试解析JSON
            try:
                if result_text.startswith("```json"):
                    result_text = result_text[7:]
                if result_text.startswith("```"):
                    result_text = result_text[3:]
                if result_text.endswith("```"):
                    result_text = result_text[:-3]
                result_text = result_text.strip()

                result = json.loads(result_text)

                # 添加元数据
                result["generated_at"] = datetime.now().isoformat()
                result["generator_model"] = self.model
                result["image_count"] = len(image_files)

                # 计算质量评分
                quality_scores = self.scorer.score(result)
                result["quality_scores"] = quality_scores

                if existing_data and "reviewed" in existing_data:
                    result["reviewed"] = False
                    result["reviewer"] = None

                print(f"  成功生成真值标注 (质量评分: {quality_scores['total']:.1f}/{quality_scores['grade']})")
                return result

            except json.JSONDecodeError as e:
                print(f"  错误: AI返回的不是有效的JSON格式")
                print(f"  原始响应: {result_text[:200]}...")
                return None

        except Exception as e:
            print(f"  错误: API调用失败 - {e}")
            return None

    # ========================================================================
    # 多模型对比生成（v3.0新增）
    # ========================================================================

    def analyze_case_multi_model(self, case_dir: Path, models: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """
        使用多个模型对比生成，选择最佳结果

        Args:
            case_dir: 案例目录路径
            models: 模型列表，None则使用默认列表

        Returns:
            最佳标注结果
        """
        if models is None:
            models = ["gpt-4o", "claude-3-5-sonnet-20241022", "gemini-2.5-pro"]

        case_info = self._parse_case_name(case_dir.name)
        print(f"\n多模型对比分析: {case_info['case_id']}")
        print(f"  使用模型: {', '.join(models)}")

        results = []

        for model in models:
            print(f"\n  尝试模型: {model}")
            try:
                # 临时切换模型
                original_model = self.model
                self.model = model

                result = self.analyze_case(case_dir)

                # 恢复原模型
                self.model = original_model

                if result:
                    results.append({
                        'model': model,
                        'result': result,
                        'score': result.get('quality_scores', {}).get('total', 0)
                    }
            except Exception as e:
                print(f"    模型 {model} 失败: {e}")

        if not results:
            return None

        # 选择质量分数最高的结果
        best = max(results, key=lambda x: x['score'])
        best_result = best['result']

        # 添加多模型对比信息
        best_result['multi_model_comparison'] = {
            'models_tested': len(models),
            'successful_models': len(results),
            'selected_model': best['model'],
            'all_scores': {r['model']: r['score'] for r in results}
        }

        print(f"\n  ✓ 选择模型: {best['model']} (评分: {best['score']:.1f})")

        return best_result

    # ========================================================================
    # 模板功能（v3.0新增）
    # ========================================================================

    def list_templates(self) -> None:
        """列出所有可用模板"""
        templates = self.template_manager.list_templates()
        print("\n可用模板:")
        for name in templates:
            template = self.template_manager.get_template(name)
            desc = template.get('description', '无描述') if template else 'N/A'
            print(f"  - {name}: {desc}")

    def apply_template_to_case(self, case_id: str, template_name: str, output_dir: str) -> bool:
        """应用模板到指定案例"""
        template = self.template_manager.get_template(template_name)
        if not template:
            print(f"错误: 模板 '{template_name}' 不存在")
            return False

        case_info = self._parse_case_name(case_id)
        result = self.template_manager.apply_template(case_info, template_name)

        if result:
            output_path = Path(output_dir) / f"{case_id}.json"
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            print(f"  ✓ 已应用模板 '{template_name}' 到 {case_id}")
            return True

        return False

    # ========================================================================
    # Excel导入功能（v3.0新增）
    # ========================================================================

    def import_from_excel(self, excel_path: str, output_dir: str = "workspace/data/ground_truth") -> int:
        """
        从Excel导入标注数据

        Args:
            excel_path: Excel文件路径
            output_dir: 输出目录

        Returns:
            导入的数量
        """
        if not HAS_PANDAS:
            print("错误: 需要安装 pandas 库")
            print("安装命令: pip install pandas openpyxl")
            return 0

        excel_path_obj = Path(excel_path)
        if not excel_path_obj.exists():
            print(f"错误: Excel文件不存在: {excel_path}")
            return 0

        print(f"\n从Excel导入标注: {excel_path}")

        try:
            # 读取Excel
            df = pd.read_excel(excel_path, sheet_name='真值标注')

            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            count = 0
            for _, row in df.iterrows():
                case_id = row.get('案例ID', '')
                if not case_id:
                    continue

                # 构建标注数据
                annotation = {
                    'case_id': case_id,
                    'fault_type': row.get('故障类型', ''),
                    'severity': row.get('严重程度', ''),
                    'ground_truth_features': row.get('特征列表', '').split(' | ') if pd.notna(row.get('特征列表')) else [],
                    'diagnostic_reasoning': row.get('诊断推理', ''),
                    'suggestions': row.get('建议措施', '').split(' | ') if pd.notna(row.get('建议措施')) else [],
                    'imported_from': str(excel_path_obj),
                    'imported_at': datetime.now().isoformat()
                }

                # 保存
                output_file = output_path / f"{case_id}.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(annotation, f, ensure_ascii=False, indent=2)

                count += 1
                print(f"  ✓ 导入: {case_id}")

            print(f"\n导入完成! 共导入 {count} 个标注")
            return count

        except Exception as e:
            print(f"错误: 导入失败 - {e}")
            return 0

    # ========================================================================
    # 批量导入外部数据（v3.0新增）
    # ========================================================================

    def import_from_json(self, json_path: str, output_dir: str = "workspace/data/ground_truth") -> int:
        """
        从JSON文件批量导入标注

        Args:
            json_path: JSON文件路径
            output_dir: 输出目录

        Returns:
            导入的数量
        """
        json_path_obj = Path(json_path)
        if not json_path_obj.exists():
            print(f"错误: JSON文件不存在: {json_path}")
            return 0

        print(f"\n从JSON导入标注: {json_path}")

        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            count = 0

            # 支持两种格式：单个对象或数组
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict) and 'annotations' in data:
                items = data['annotations']
            else:
                items = [data]

            for item in items:
                case_id = item.get('case_id', '')
                if not case_id:
                    continue

                # 添加导入元数据
                item['imported_from'] = str(json_path_obj)
                item['imported_at'] = datetime.now().isoformat()

                # 保存
                output_file = output_path / f"{case_id}.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(item, f, ensure_ascii=False, indent=2)

                count += 1
                print(f"  ✓ 导入: {case_id}")

            print(f"\n导入完成! 共导入 {count} 个标注")
            return count

        except Exception as e:
            print(f"错误: 导入失败 - {e}")
            return 0

    # ========================================================================
    # 版本控制功能（v3.0新增）
    # ========================================================================

    def save_version(self, annotation: Dict) -> int:
        """保存标注的版本"""
        return self.version_manager.save_version(annotation)

    def list_versions(self, case_id: str) -> None:
        """列出案例的所有版本"""
        versions = self.version_manager.list_versions(case_id)

        if not versions:
            print(f"案例 {case_id} 没有版本历史")
            return

        print(f"\n案例 {case_id} 的版本历史:")
        for v in versions:
            current_mark = " (当前)" if v['is_current'] else ""
            print(f"  v{v['version']}: {v['created_at']}{current_mark}")

    def restore_version(self, case_id: str, version: int, output_dir: str) -> bool:
        """恢复指定版本"""
        print(f"\n恢复案例 {case_id} 到版本 {version}")

        annotation = self.version_manager.restore_version(case_id, version)
        if not annotation:
            print(f"错误: 版本 {version} 不存在")
            return False

        output_path = Path(output_dir) / f"{case_id}.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(annotation, f, ensure_ascii=False, indent=2)

        print(f"  ✓ 版本 {version} 已恢复")
        return True

    # ========================================================================
    # 原有功能（保持兼容）
    # ========================================================================

    def generate_all(self, images_dir: str = "workspace/images",
                    output_dir: str = "workspace/data/ground_truth",
                    incremental: bool = False,
                    enable_versioning: bool = False,
                    multi_model: bool = False) -> int:
        """批量生成所有案例的真值标注"""
        images_path = Path(images_dir)
        output_path = Path(output_dir)

        if not images_path.exists():
            print(f"错误: 图片目录不存在: {images_dir}")
            return 0

        output_path.mkdir(parents=True, exist_ok=True)

        case_dirs = [d for d in images_path.iterdir() if d.is_dir() and d.name.startswith("案例")]
        print(f"\n找到 {len(case_dirs)} 个案例目录")

        if incremental:
            existing_files = set()
            for f in output_path.glob("*.json"):
                existing_files.add(f.stem)
            print(f"增量模式: 跳过已存在的 {len(existing_files)} 个案例")
            case_dirs = [d for d in case_dirs if d.name not in existing_files]
            print(f"待处理案例数: {len(case_dirs)}")

        success_count = 0

        for case_dir in sorted(case_dirs):
            if multi_model:
                result = self.analyze_case_multi_model(case_dir)
            else:
                result = self.analyze_case(case_dir)

            if result:
                # 保存版本
                if enable_versioning:
                    self.save_version(result)

                output_file = output_path / f"{case_dir.name}.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

                print(f"  已保存: {output_file}")
                success_count += 1

        print(f"\n完成! 成功生成 {success_count}/{len(case_dirs)} 个真值标注文件")
        return success_count

    def review_mode(self, images_dir: str = "workspace/images",
                   output_dir: str = "workspace/data/ground_truth") -> None:
        """交互式审核模式"""
        output_path = Path(output_dir)

        if not output_path.exists():
            print(f"错误: 输出目录不存在: {output_dir}")
            return

        json_files = sorted(output_path.glob("*.json"))
        if not json_files:
            print("未找到任何标注文件")
            return

        print(f"\n找到 {len(json_files)} 个标注文件")
        print("=" * 60)
        print("审核模式操作说明:")
        print("  a/y - 通过审核")
        print("  r   - 重新生成此标注")
        print("  e   - 编辑此标注")
        print("  s   - 跳过当前标注")
        print("  v   - 查看版本历史")
        print("  q   - 退出审核模式")
        print("=" * 60)

        current_index = 0
        reviewed_count = 0

        while current_index < len(json_files):
            json_file = json_files[current_index]
            case_id = json_file.stem

            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 显示标注内容
            print(f"\n{'=' * 60}")
            print(f"[{current_index + 1}/{len(json_files)}] 案例: {case_id}")
            print(f"{'=' * 60}")

            # 显示质量评分
            if 'quality_scores' in data:
                scores = data['quality_scores']
                print(f"质量评分: {scores['total']:.1f}/100 ({scores['grade']} - {scores['grade_desc']})")

            print(f"故障类型: {data.get('fault_type', 'N/A')}")
            print(f"严重程度: {data.get('severity', 'N/A')}")
            print(f"生成时间: {data.get('generated_at', 'N/A')}")
            print(f"已审核: {'是' if data.get('reviewed', False) else '否'}")

            # 获取用户输入
            while True:
                choice = input(f"\n审核 [{case_id}] (a/r/e/s/v/q): ").strip().lower()

                if choice in ['a', 'y', '']:
                    data['reviewed'] = True
                    data['reviewer'] = 'manual'
                    data['reviewed_at'] = datetime.now().isoformat()

                    with open(json_file, 'w', encoding='utf-8') as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)

                    print("  ✓ 已标记为已审核")
                    reviewed_count += 1
                    current_index += 1
                    break

                elif choice == 'r':
                    print("  正在重新生成...")
                    images_path = Path(images_dir)
                    case_dir = images_path / case_id

                    if case_dir.exists():
                        new_result = self.analyze_case(case_dir)
                        if new_result:
                            new_result['reviewed'] = False
                            with open(json_file, 'w', encoding='utf-8') as f:
                                json.dump(new_result, f, ensure_ascii=False, indent=2)
                            print("  ✓ 重新生成完成，请重新审核")
                        else:
                            print("  ✗ 重新生成失败")
                    else:
                        print(f"  ✗ 找不到案例目录: {case_dir}")
                    break

                elif choice == 'e':
                    print("\n编辑模式:")
                    print("1. 故障类型")
                    print("2. 严重程度")
                    print("3. 诊断推理")

                    field_choice = input("选择要编辑的字段 (1-3): ").strip()

                    if field_choice == '1':
                        new_value = input(f"故障类型 [{data.get('fault_type', '')}]: ").strip()
                        if new_value:
                            data['fault_type'] = new_value
                    elif field_choice == '2':
                        new_value = input(f"严重程度 [{data.get('severity', '')}]: ").strip()
                        if new_value:
                            data['severity'] = new_value
                    elif field_choice == '3':
                        print(f"当前诊断推理: {data.get('diagnostic_reasoning', '')}")
                        new_value = input("新的诊断推理: ").strip()
                        if new_value:
                            data['diagnostic_reasoning'] = new_value

                    # 重新计算质量评分
                    data['quality_scores'] = self.scorer.score(data)

                    with open(json_file, 'w', encoding='utf-8') as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                    print("  ✓ 保存修改")

                elif choice == 's':
                    print("  ⊗ 已跳过")
                    current_index += 1
                    break

                elif choice == 'v':
                    self.list_versions(case_id)

                elif choice == 'q':
                    print(f"\n审核结束")
                    print(f"已审核: {reviewed_count}/{len(json_files)}")
                    return

                else:
                    print("  无效选择，请重试")

        print(f"\n审核完成! 共审核 {reviewed_count}/{len(json_files)} 个标注")

    def batch_modify(self, output_dir: str = "workspace/data/ground_truth",
                    modify_instruction: str = "") -> int:
        """批量修改已有标注"""
        output_path = Path(output_dir)

        if not output_path.exists():
            print(f"错误: 输出目录不存在: {output_dir}")
            return 0

        json_files = list(output_path.glob("*.json"))
        if not json_files:
            print("未找到任何标注文件")
            return 0

        print(f"找到 {len(json_files)} 个标注文件")
        print(f"\n批量修改指令: {modify_instruction}")

        # 示例：统一修改严重程度
        if "严重程度=中" in modify_instruction:
            for json_file in json_files:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                data['severity'] = '中'
                data['modified'] = True
                data['modified_at'] = datetime.now().isoformat()

                # 重新计算质量评分
                data['quality_scores'] = self.scorer.score(data)

                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)

                print(f"  已修改: {json_file.name}")

            return len(json_files)

        print("未识别的修改指令")
        return 0

    def export_to_excel(self, output_dir: str = "workspace/data/ground_truth",
                       excel_path: str = "workspace/output/ground_truth_export.xlsx") -> bool:
        """导出标注为Excel格式"""
        if not HAS_PANDAS:
            print("错误: 需要安装 pandas 库")
            print("安装命令: pip install pandas openpyxl")
            return False

        output_path = Path(output_dir)

        if not output_path.exists():
            print(f"错误: 输出目录不存在: {output_dir}")
            return False

        json_files = sorted(output_path.glob("*.json"))
        if not json_files:
            print("未找到任何标注文件")
            return False

        print(f"正在导出 {len(json_files)} 个标注到Excel...")

        rows = []
        for json_file in json_files:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            quality = data.get('quality_scores', {})
            row = {
                '案例ID': data.get('case_id', ''),
                '设备类型': data.get('case_id', '').split('-')[1] if '-' in data.get('case_id', '') else '',
                '故障类型': data.get('fault_type', ''),
                '严重程度': data.get('severity', ''),
                '特征数量': len(data.get('ground_truth_features', [])),
                '特征列表': ' | '.join(data.get('ground_truth_features', [])),
                '诊断推理': data.get('diagnostic_reasoning', ''),
                '建议措施': ' | '.join(data.get('suggestions', [])),
                '生成时间': data.get('generated_at', ''),
                '生成模型': data.get('generator_model', ''),
                '图片数量': data.get('image_count', 0),
                '已审核': '是' if data.get('reviewed', False) else '否',
                '审核者': data.get('reviewer', ''),
                '质量评分': f"{quality.get('total', 0):.1f}",
                '质量等级': quality.get('grade', 'N/A')
            }
            rows.append(row)

        df = pd.DataFrame(rows)
        Path(excel_path).parent.mkdir(parents=True, exist_ok=True)

        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='真值标注', index=False)

            stats_data = {
                '统计项': ['总案例数', '已审核数', '未审核数', '平均质量分'],
                '数量': [
                    len(rows),
                    sum(1 for r in rows if r['已审核'] == '是'),
                    sum(1 for r in rows if r['已审核'] == '否'),
                    sum(r['质量评分'] for r in rows if r['质量评分']) / len(rows) if rows else 0
                ]
            }
            stats_df = pd.DataFrame(stats_data)
            stats_df.to_excel(writer, sheet_name='统计', index=False)

        print(f"✓ 导出完成: {excel_path}")
        return True


# ============================================================================
# 主程序
# ============================================================================

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='真值标注自动生成工具 v3.0',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 生成所有标注
  python tools/generate_ground_truth.py

  # 多模型对比生成
  python tools/generate_ground_truth.py --multi-model

  # 启用版本控制
  python tools/generate_ground_truth.py --enable-versioning

  # 列出可用模板
  python tools/generate_ground_truth.py --list-templates

  # 应用模板
  python tools/generate_ground_truth.py --apply-template 案例1-汽轮机-汽封摩擦 汽轮机-通用

  # 从Excel导入
  python tools/generate_ground_truth.py --import-excel data.xlsx

  # 从JSON导入
  python tools/generate_ground_truth.py --import-json data.json

  # 查看版本历史
  python tools/generate_ground_truth.py --versions 案例1-汽轮机-汽封摩擦

  # 恢复版本
  python tools/generate_ground_truth.py --restore 案例1-汽轮机-汽封摩擦 2
        """
    )

    # 原有参数
    parser.add_argument('--incremental', '-i', action='store_true',
                       help='增量模式：只生成新案例')
    parser.add_argument('--review', '-r', action='store_true',
                       help='交互式审核模式')
    parser.add_argument('--export', '-e', action='store_true',
                       help='导出为Excel格式')
    parser.add_argument('--batch-modify', '-m', metavar='INSTRUCTION',
                       help='批量修改模式')
    parser.add_argument('--images-dir', default='workspace/images')
    parser.add_argument('--output-dir', default='workspace/data/ground_truth')
    parser.add_argument('--excel-path', default='workspace/output/ground_truth_export.xlsx')

    # v3.0 新增参数
    parser.add_argument('--multi-model', action='store_true',
                       help='多模型对比生成模式')
    parser.add_argument('--enable-versioning', action='store_true',
                       help='启用版本控制')
    parser.add_argument('--list-templates', action='store_true',
                       help='列出所有可用模板')
    parser.add_argument('--apply-template', nargs=2, metavar=('CASE_ID', 'TEMPLATE'),
                       help='应用模板到指定案例')
    parser.add_argument('--import-excel', metavar='PATH',
                       help='从Excel文件导入标注')
    parser.add_argument('--import-json', metavar='PATH',
                       help='从JSON文件导入标注')
    parser.add_argument('--versions', metavar='CASE_ID',
                       help='查看指定案例的版本历史')
    parser.add_argument('--restore', nargs=2, metavar=('CASE_ID', 'VERSION'),
                       help='恢复指定案例的版本')

    args = parser.parse_args()

    # API配置
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        print("错误: 未设置OPENAI_API_KEY环境变量")
        print("请设置: export OPENAI_API_KEY=your_api_key")
        sys.exit(1)

    try:
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from evaluate import CONFIG
        base_url = CONFIG.api_base_url
        model = getattr(CONFIG, 'models', ["gpt-4o"])[0] if CONFIG.models else "gpt-4o"
    except ImportError:
        base_url = "https://api2.aigcbest.top/v1"
        model = "gpt-4o"

    print("=" * 60)
    print("真值标注自动生成工具 v3.0")
    print("=" * 60)
    print(f"API地址: {base_url}")
    print(f"使用模型: {model}")

    # 创建生成器
    generator = GroundTruthGenerator(
        api_key=api_key,
        base_url=base_url,
        model=model
    )

    # 初始化默认模板
    generator.template_manager.create_default_templates()

    # 处理不同功能
    if args.list_templates:
        generator.list_templates()

    elif args.apply_template:
        case_id, template_name = args.apply_template
        generator.apply_template_to_case(case_id, template_name, args.output_dir)

    elif args.import_excel:
        generator.import_from_excel(args.import_excel, args.output_dir)

    elif args.import_json:
        generator.import_from_json(args.import_json, args.output_dir)

    elif args.versions:
        generator.list_versions(args.versions)

    elif args.restore:
        case_id, version = args.restore
        generator.restore_version(case_id, int(version), args.output_dir)

    elif args.review:
        print("\n" + "=" * 60)
        print("审核模式")
        print("=" * 60)
        generator.review_mode(args.images_dir, args.output_dir)

    elif args.export:
        print("\n" + "=" * 60)
        print("导出模式")
        print("=" * 60)
        generator.export_to_excel(args.output_dir, args.excel_path)

    elif args.batch_modify:
        print("\n" + "=" * 60)
        print("批量修改模式")
        print("=" * 60)
        count = generator.batch_modify(args.output_dir, args.batch_modify)
        print(f"\n修改完成! 共修改 {count} 个标注文件")

    else:
        # 默认：生成模式
        print("\n" + "=" * 60)
        mode_parts = []
        if args.incremental:
            mode_parts.append("增量模式")
        if args.multi_model:
            mode_parts.append("多模型对比")
        if args.enable_versioning:
            mode_parts.append("版本控制")
        if not mode_parts:
            mode_parts.append("生成模式")

        print(" ".join(mode_parts))
        print("=" * 60)

        count = generator.generate_all(
            args.images_dir,
            args.output_dir,
            args.incremental,
            args.enable_versioning,
            args.multi_model
        )

        print(f"\n生成完成! 共生成 {count} 个真值标注文件")
        print(f"审核命令: python {__file__} --review")


if __name__ == "__main__":
    main()
