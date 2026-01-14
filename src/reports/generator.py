"""报告生成器"""

import os
from datetime import datetime
from typing import List, Any


class ReportGenerator:
    """报告生成器"""

    def __init__(self, file_service=None):
        if file_service is None:
            from ..services.file_service import FileService
            self.file_service = FileService()
        else:
            self.file_service = file_service

    def generate_single_model_report(self, result, output_dir: str) -> str:
        """生成单模型评估报告

        Args:
            result: 评估结果
            output_dir: 输出目录

        Returns:
            报告文件路径
        """
        content = self._render_single_model_template(result)

        # 保存报告（文件名不带时间戳，因为文件夹已经带时间戳）
        filename = f"{result.model}_评估报告.md"
        output_path = os.path.join(output_dir, filename)
        self.file_service.save_report(content, output_path)

        return output_path

    def generate_comparison_report(self, results, output_dir: str) -> str:
        """生成模型对比报告

        Args:
            results: 评估结果列表
            output_dir: 输出目录

        Returns:
            报告文件路径
        """
        content = self._render_comparison_template(results)

        # 保存报告（文件名不带时间戳，因为文件夹已经带时间戳）
        filename = f"模型对比报告.md"
        output_path = os.path.join(output_dir, filename)
        self.file_service.save_report(content, output_path)

        return output_path

    def _render_single_model_template(self, result) -> str:
        """渲染单模型报告模板"""
        # 渲染稳定性部分（如果启用）
        stability_section = ""
        if result.stability_detail:
            stability_section = self._render_stability_section(result)

        # 渲染时间评估部分（如果启用）
        time_section = ""
        if result.time_detail is not None:
            time_section = self._render_time_section(result)

        # 渲染多次调用详情（如果有）
        repeat_calls_section = ""
        if any(d.repeat_calls > 1 for d in result.case_details if d):
            repeat_calls_section = self._render_repeat_calls_details(result)

        template = f"""# 模型评估报告 - {result.model}

**生成时间**: {result.timestamp}
**案例总数**: {result.total_cases}

---

## 1. 总体评分

| 指标 | 得分 |
|------|------|
| **综合得分** | **{result.total_score:.2f}** |
| 视觉提取得分 | {result.visual_score:.2f} |
| 分析推理得分 | {result.analysis_score:.2f} |
| 诊断质量得分 | {result.diagnosis_score:.2f} |
| 准确性得分 | {result.accuracy_score:.2f} |
| 稳定性得分 | {result.stability_score:.2f} |
| 时间得分 | {result.time_score:.2f} |

---

## 2. 稳定性评估

{stability_section}

---

## 3. 时间评估

{time_section}

---

## 4. PRF指标

| 指标 | 数值 |
|------|------|
| Precision (精确率) | {result.accuracy_detail.precision * 100:.2f}% |
| Recall (召回率) | {result.accuracy_detail.recall * 100:.2f}% |
| F1-Score | {result.accuracy_detail.f1_score * 100:.2f}% |
| 正确数量 | {result.accuracy_detail.correct_count}/{result.accuracy_detail.total_count} |

{self._render_accuracy_criteria()}

---

## 5. 多次调用详情

{repeat_calls_section}

---

## 6. 详细评估

### 6.1 视觉部分评估 ({result.visual_score:.2f}分)

{self._render_visual_criteria()}

{self._render_visual_detail(result.visual_detail)}

### 6.2 分析部分评估 ({result.analysis_score:.2f}分)

{self._render_analysis_criteria()}

{self._render_analysis_detail(result.analysis_detail)}

### 6.3 诊断部分评估 ({result.diagnosis_score:.2f}分)

{self._render_diagnosis_criteria()}

{self._render_diagnosis_detail(result.diagnosis_detail)}

---

## 7. 案例详情

| 案例 | 视觉 | 分析 | 诊断 | 准确性 | 总评 |
|------|:----:|:----:|:----:|:------:|:----:|
{self._render_case_table(result.case_details)}

---

## 8. 调试信息与详细分析

### 8.1 诊断解析详情

{self._render_raw_diagnoses(result.case_details)}

### 8.2 故障类型语义映射

本系统支持以下语义同义词映射，用于评估准确性：

<details>
<summary>📋 点击展开/收起语义映射表</summary>

#### 汽轮机故障类型
| 标准名称 | 语义同义词 |
|----------|-----------|
| 汽封摩擦 | 动静摩擦、径向摩擦、摩擦 |
| 质量不平衡 | 转子不平衡、突发性不平衡、突发不平衡、不平衡 |
| 轴弯曲 | 转子弯曲、转子热弯曲 |
| 油膜振荡 | 油膜振荡 |
| 转子不对中 | 不对中、转子不对中 |

#### 压缩机故障类型
| 标准名称 | 语义同义词 |
|----------|-----------|
| 断叶片 | 叶片断裂、叶片损伤、叶片损伤断裂、转子叶片损伤断裂、转子叶片断裂 |
| 转子不平衡 | 质量不平衡、突发性不平衡、突发不平衡、不平衡 |
| 轴弯曲 | 转子弯曲、转子热弯曲 |
| 油膜振荡 | 轴承油膜振荡 |
| 转子不对中 | 不对中、对中不良 |

**注意**: 评估时会将上述语义同义词视为相同故障类型。
</details>

### 7.3 AI输出格式支持

系统支持以下AI模型输出格式进行自动解析：

<details>
<summary>📋 点击展开/收起支持的输出格式</summary>

#### Markdown格式 (优先级最高)
```
故障类型：[不平衡类-转子叶片损伤断裂、进异物]
严重程度：[高]
结论 A（概率 95%）：[XXX故障]
```

#### o3-high纯文本格式
```
故障类型：不平衡类-转子叶片损伤/平衡块脱落（突发性不平衡）
严重程度：中
结论（100%）：突发性不平衡类故障
```

#### 其他通用格式
```
故障类型：突发性不平衡类故障
诊断为：突发性不平衡类故障
判断为：转子不平衡故障
```

**解析规则**:
1. 按优先级尝试多种模式，分数越高越优先
2. 自动清理前缀分类(如"不平衡类-转子不平衡" → "转子不平衡")
3. 自动添加"故障"后缀(如果没有的话)
4. 排除无效前缀词(该、是、存在、设备、机组等)
</details>

---

## 9. 错误分析

{self._render_error_cases(result.error_cases)}

---

## 10. 改进建议

{self._generate_suggestions(result)}

---

*报告由工业旋转机组故障诊断评估系统自动生成*
"""
        return template

    def _render_comparison_template(self, results) -> str:
        """渲染对比报告模板"""
        # 按总分排序
        sorted_results = sorted(results, key=lambda r: r.total_score, reverse=True)

        # 检查是否有模型启用了稳定性评估
        has_stability = any(r.stability_detail is not None for r in results)

        header = f"""# 模型对比报告

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**模型数量**: {len(results)}
**案例总数**: {results[0].total_cases if results else 0}

---

## 1. 综合排名

{self._render_ranking_table(sorted_results, has_stability)}

---

## 2. 详细对比

### 2.1 视觉提取得分对比

| 模型 | 完整性 | 准确性 | 详细度 | 总分 |
|------|:------:|:------:|:------:|:----:|
{self._render_visual_comparison(sorted_results)}

### 2.2 PRF指标对比

| 模型 | Precision | Recall | F1-Score |
|------|:---------:|:------:|:--------:|
{self._render_prf_comparison(sorted_results)}

---

## 3. 结论

{self._generate_comparison_conclusion(sorted_results)}

---

*报告由工业旋转机组故障诊断评估系统自动生成*
"""
        return header

    def _render_visual_detail(self, score) -> str:
        """渲染视觉详细评分"""
        if not score:
            return "N/A"
        return f"""
| 评估项 | 得分 | 权重 |
|--------|:----:|:----:|
| 特征完整性 | {score.completeness:.2f} | 30% |
| 特征准确性 | {score.accuracy:.2f} | 30% |
| 特征详细度 | {score.detail:.2f} | 20% |
| 图谱引用 | {score.reference:.2f} | 10% |
| 无臆造 | {score.no_fabrication:.2f} | 10% |
"""

    def _render_analysis_detail(self, score) -> str:
        """渲染分析详细评分"""
        if not score:
            return "N/A"
        return f"""
| 评估项 | 得分 | 权重 |
|--------|:----:|:----:|
| 推理逻辑 | {score.logic:.2f} | 30% |
| 证据充分性 | {score.evidence:.2f} | 25% |
| 逻辑闭环 | {score.closure:.2f} | 25% |
| 无捏造 | {score.no_fabrication:.2f} | 20% |
"""

    def _render_diagnosis_detail(self, score) -> str:
        """渲染诊断详细评分"""
        if not score:
            return "N/A"
        return f"""
| 评估项 | 得分 | 权重 |
|--------|:----:|:----:|
| 结论格式 | {score.format:.2f} | 15% |
| 故障类型 | {score.fault_type:.2f} | 25% |
| 严重程度 | {score.severity:.2f} | 15% |
| 建议措施 | {score.suggestions:.2f} | 25% |
| 唯一性 | {score.uniqueness:.2f} | 10% |
| 概率合理 | {score.probability:.2f} | 10% |
"""

    def _render_case_table(self, case_details) -> str:
        """渲染案例表格"""
        rows = []
        for detail in case_details:
            status = "✓" if detail.is_correct else "✗"
            avg_score = (detail.visual_score + detail.analysis_score + detail.diagnosis_score) / 3
            # 添加重复调用标识
            repeat_mark = f" ({detail.repeat_calls}次调用)" if detail.repeat_calls > 1 else ""
            rows.append(f"| {detail.case_id}{repeat_mark} | {detail.visual_score:.1f} | {detail.analysis_score:.1f} | "
                       f"{detail.diagnosis_score:.1f} | {status} | {avg_score:.1f} |")
        return "\n".join(rows)

    def _render_raw_diagnoses(self, case_details) -> str:
        """渲染原始诊断输出（调试用）"""
        if not case_details:
            return "无案例详情"

        rows = []
        for detail in case_details:
            # 状态标识
            status_icon = "✅" if detail.is_correct else "❌"
            status_text = "正确" if detail.is_correct else "错误"

            rows.append(f"### {detail.case_id} {status_icon} ({status_text})")
            rows.append("")

            # 提取结果表格
            rows.append("| 项目 | 提取结果 |")
            rows.append("|------|----------|")
            rows.append(f"| **故障类型** | `{detail.predicted_fault or '(未提取到)'}` |")
            rows.append(f"| **真值故障** | `{detail.ground_truth_fault}` |")
            rows.append(f"| **匹配状态** | {'✓ 匹配' if detail.is_correct else '✗ 不匹配'} |")

            # 错误信息
            if detail.error_message and not detail.is_correct:
                rows.append(f"| **错误分析** | {detail.error_message} |")

            # 评分详情
            rows.append("")
            rows.append("**各维度得分**:")
            rows.append(f"- 视觉: {detail.visual_score:.1f}")
            rows.append(f"- 分析: {detail.analysis_score:.1f}")
            rows.append(f"- 诊断: {detail.diagnosis_score:.1f}")
            rows.append("")

            # 原始诊断输出
            if detail.raw_diagnosis:
                # 检查原始输出是否只包含空对象或空白
                cleaned = detail.raw_diagnosis.strip()
                if cleaned == '{}' or cleaned == '' or len(cleaned) < 10:
                    rows.append("**原始诊断输出**: (输出为空或无效)")
                else:
                    # 显示原始诊断输出（截取前500字符避免过长）
                    preview = detail.raw_diagnosis[:500]
                    if len(detail.raw_diagnosis) > 500:
                        preview += "..."
                    rows.append("**原始诊断输出** (前500字符):")
                    # 使用HTML代码块，只转义HTML特殊字符，不转义反引号
                    escaped = preview.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    rows.append(f'<pre><code>{escaped}</code></pre>')
            else:
                rows.append("**原始诊断输出**: (无输出)")
            rows.append("")
            rows.append("<hr/>")
            rows.append("")

        return "\n".join(rows)

    def _render_error_cases(self, error_cases) -> str:
        """渲染错误案例"""
        if not error_cases:
            return "无错误案例 ✅"
        rows = ["### 错误案例列表", ""]
        for i, error in enumerate(error_cases, 1):
            rows.append(f"**{i}. 案例: {error.case_id}**")
            rows.append(f"- 错误类型: {error.error_type}")
            rows.append(f"- 预期: {error.expected}")
            rows.append(f"- 实际: {error.actual}")
            if error.analysis:
                rows.append(f"- 分析: {error.analysis}")
            rows.append("")
        return "\n".join(rows)

    def _render_ranking_table(self, results, has_stability=False) -> str:
        """渲染排名表格"""
        # 表头
        if has_stability:
            header = "| 排名 | 模型 | 综合得分 | 视觉 | 分析 | 诊断 | 准确性 | 稳定性 |\n"
            separator = "|:----:|------|:--------:|:----:|:----:|:----:|:------:|:------:|\n"
        else:
            header = "| 排名 | 模型 | 综合得分 | 视觉 | 分析 | 诊断 | 准确性 |\n"
            separator = "|:----:|------|:--------:|:----:|:----:|:----:|:------:|\n"

        # 数据行
        rows = []
        for i, result in enumerate(results, 1):
            if has_stability:
                stability = f"{result.stability_score:.1f}" if result.stability_detail else "N/A"
                rows.append(f"| {i} | {result.model} | **{result.total_score:.2f}** | "
                           f"{result.visual_score:.1f} | {result.analysis_score:.1f} | "
                           f"{result.diagnosis_score:.1f} | {result.accuracy_score:.1f} | {stability} |")
            else:
                rows.append(f"| {i} | {result.model} | **{result.total_score:.2f}** | "
                           f"{result.visual_score:.1f} | {result.analysis_score:.1f} | "
                           f"{result.diagnosis_score:.1f} | {result.accuracy_score:.1f} |")

        return header + separator + "\n".join(rows)

    def _render_visual_comparison(self, results) -> str:
        """渲染视觉得分对比"""
        rows = []
        for result in results:
            if result.visual_detail:
                rows.append(f"| {result.model} | {result.visual_detail.completeness:.1f} | "
                           f"{result.visual_detail.accuracy:.1f} | {result.visual_detail.detail:.1f} | "
                           f"{result.visual_score:.1f} |")
        return "\n".join(rows)

    def _render_prf_comparison(self, results) -> str:
        """渲染PRF对比"""
        rows = []
        for result in results:
            if result.accuracy_detail:
                rows.append(f"| {result.model} | {result.accuracy_detail.precision:.3f} | "
                           f"{result.accuracy_detail.recall:.3f} | {result.accuracy_detail.f1_score:.3f} |")
        return "\n".join(rows)

    def _generate_suggestions(self, result) -> str:
        """生成改进建议"""
        suggestions = []

        # 视觉部分
        if result.visual_score < 70:
            suggestions.append("- **视觉提取**: 建议加强图谱特征的完整性识别，注意提取关键频率、幅值、相位等数值特征")

        # 分析部分
        if result.analysis_score < 70:
            suggestions.append("- **分析推理**: 建议增强因果链的逻辑性，确保推理基于图谱特征证据")

        # 诊断部分
        if result.diagnosis_score < 70:
            suggestions.append("- **诊断结论**: 建议注意输出格式规范，确保故障类型来源于知识库")

        # 准确性
        if result.accuracy_score < 70:
            suggestions.append(f"- **准确性**: 当前F1-Score为{result.accuracy_detail.f1_score:.2f}，建议加强对常见故障类型的学习")

        if not suggestions:
            return "整体表现优秀，继续保持！"

        return "\n".join(suggestions)

    def _render_visual_criteria(self) -> str:
        """渲染视觉评估标准"""
        return """
<details>
<summary>📋 点击展开/收起评估标准</summary>

#### 视觉部分评估标准

评估模型对振动图谱特征的提取能力和准确性。

| 评估项 | 权重 | 评分标准 |
|--------|:----:|----------|
| **特征完整性** | 30% | 检查是否提取关键特征：峰值、频率、幅值、相位、趋势、波形、频谱<br>• 完整提取(7个): 100分<br>• 部分提取: 按比例计分<br>• 无特征: 0分 |
| **特征准确性** | 30% | 对比真值特征，检查提取的特征是否准确<br>• 全部匹配: 100分<br>• 部分匹配: 按比例计分<br>• 无匹配: 0分 |
| **特征详细度** | 20% | 检查特征描述的细致程度<br>• 包含具体数值、单位(Hz/μm/度): 50分<br>• 文本长度≥500字: 50分<br>• 最低0分，最高100分 |
| **图谱引用** | 10% | 检查是否正确引用图片<br>• 包含图片引用标记(图/图片/png/jpg/图像/图谱): 100分<br>• 无引用: 0分 |
| **无臆造** | 10% | 检查是否仅基于真实图谱特征<br>• 使用合理专业术语(频率/幅值/相位/振动/转速/GAP/1X/2X/0.5X): 按比例计分 |

**计算公式**: 总分 = 完整性×0.3 + 准确性×0.3 + 详细度×0.2 + 图谱引用×0.1 + 无臆造×0.1
</details>
"""

    def _render_analysis_criteria(self) -> str:
        """渲染分析评估标准"""
        return """
<details>
<summary>📋 点击展开/收起评估标准</summary>

#### 分析部分评估标准

评估模型因果链推理的逻辑性和证据充分性。

| 评估项 | 权重 | 评分标准 |
|--------|:----:|----------|
| **推理逻辑** | 30% | 检查因果链的逻辑清晰度<br>• 逻辑连接词(因此/所以/由于/因为/导致/表明/显示/分析/判断/推断/可见/由此): 每个6.67分<br>• 推理步骤词(首先/其次/然后/最后/进一步): 每个13.33分<br>• 最高100分 |
| **证据充分性** | 25% | 检查推理是否基于图谱特征证据<br>• 引用证据词(从图谱/从波形/从频谱/从趋势/如图/显示/表明/可见): 每个6.25分<br>• 推理长度≥200字: 50分<br>• 最高100分 |
| **逻辑闭环** | 25% | 检查因果链是否形成完整闭环<br>• 包含结论性语句(综上/因此/结论/可以确定/判断为/诊断为/属于): 100分<br>• 无明确结论: 50分 |
| **无捏造** | 20% | 检查推理是否基于真实特征<br>• 与真值推理相似度计算: 相似度×100<br>• 默认70分 |

**计算公式**: 总分 = 推理逻辑×0.3 + 证据充分性×0.25 + 逻辑闭环×0.25 + 无捏造×0.2
</details>
"""

    def _render_diagnosis_criteria(self) -> str:
        """渲染诊断评估标准"""
        return """
<details>
<summary>📋 点击展开/收起评估标准</summary>

#### 诊断部分评估标准

评估模型诊断结论的格式规范性和准确性。

| 评估项 | 权重 | 评分标准 |
|--------|:----:|----------|
| **结论格式** | 15% | 检查是否符合规范格式<br>• 包含概率(如"95%"): 30分<br>• 包含机组+机理格式(机组/设备/汽轮机/压缩机 + 故障/问题/异常): 40分<br>• 包含严重程度(严重程度: 低/中/高): 30分 |
| **故障类型** | 25% | 检查故障类型是否正确<br>• 精确匹配真值: 100分<br>• 包含匹配: 80分<br>• 关键词匹配: 按比例最高60分<br>• 在知识库中但不匹配: 20分<br>• 不在知识库: 0分 |
| **严重程度** | 15% | 检查严重程度判断<br>• 完全匹配: 100分<br>• 相差1级(低↔中, 中↔高): 50分<br>• 相差2级或未识别: 0分 |
| **建议措施** | 25% | 检查建议措施的具体性和可执行性<br>• 包含运行建议(停机/运行/监控/调整/注意/避免): 40分<br>• 包含检修建议(检查/检修/更换/调整/维修/处理): 40分<br>• 具体性关键词(重点/具体/建议/应该/需要): 每个5分，最高20分 |
| **唯一性** | 10% | 检查结论的唯一性<br>• 单一结论且明确(诊断为/判断为/确认为/属于): 100分<br>• 概率≥90%: 100分<br>• 概率<90%: 70分<br>• 无明确结论: 50分 |
| **概率合理** | 10% | 检查双结论时概率的合理性<br>• 单一结论(无概率): 100分<br>• 概率40%-60%(合理不确定): 100分<br>• 概率≥90%或≤10%(明确单一): 90分<br>• 其他合理概率: 80分 |

**计算公式**: 总分 = 格式×0.15 + 故障类型×0.25 + 严重程度×0.15 + 建议×0.25 + 唯一性×0.1 + 概率×0.1
</details>
"""

    def _render_accuracy_criteria(self) -> str:
        """渲染准确性评估标准"""
        return """
<details>
<summary>📋 点击展开/收起评估标准</summary>

#### 准确性评估标准 (PRF指标)

基于混淆矩阵计算精确率(Precision)、召回率(Recall)和F1-Score。

| 术语 | 定义 | 说明 |
|------|------|------|
| **TP (True Positive)** | 正确诊断 | 故障类型和严重程度都正确 |
| **FP (False Positive)** | 误报 | 诊断了故障但类型或严重程度错误 |
| **FN (False Negative)** | 漏报 | 未诊断出实际存在的故障 |

**判断标准**:
- **故障类型匹配**: 精确匹配或包含匹配，支持语义同义词(如"叶片损伤"="断叶片")
- **严重程度匹配**: 允许相差1级(低↔中, 中↔高)

**计算公式**:
- **精确率** (Precision) = TP / (TP + FP) × 100%
  - 含义: 诊断为故障的案例中，真正正确的比例
- **召回率** (Recall) = TP / (TP + FN) × 100%
  - 含义: 实际故障案例中，被正确诊断出的比例
- **F1-Score** = 2 × (Precision × Recall) / (Precision + Recall)
  - 含义: 精确率和召回率的调和平均数，综合指标

**评分规则**:
- F1-Score × 100 = 准确性得分 (0-100分制)
</details>
"""

    def _generate_comparison_conclusion(self, results) -> str:
        """生成对比结论"""
        if not results:
            return "无数据"

        best = results[0]
        worst = results[-1]

        conclusion = f"""
1. **最佳模型**: {best.model} (综合得分: {best.total_score:.2f})
   - 准确性: F1-Score = {best.accuracy_detail.f1_score:.3f}
   - 正确数量: {best.accuracy_detail.correct_count}/{best.accuracy_detail.total_count}

2. **得分差距**: 最高分与最低分相差 {best.total_score - worst.total_score:.2f} 分

3. **推荐使用**:
"""

        if best.total_score >= 80:
            conclusion += f"   - **强烈推荐 {best.model}**: 各项指标均表现优秀\n"
        elif best.total_score >= 70:
            conclusion += f"   - **推荐 {best.model}**: 整体表现良好\n"
        else:
            conclusion += f"   - **谨慎使用 {best.model}**: 仍有改进空间\n"

        return conclusion

    def _render_stability_section(self, result) -> str:
        """渲染稳定性评估部分（影响总分）"""
        if not result.stability_detail:
            return """**未启用稳定性评估**

> 说明：稳定性评估需要启用多次调用功能（repeat_calls > 1）。如需启用，请在配置中设置 `enable_stability_evaluation = True` 和 `repeat_calls = 2` 或更高值。
"""

        score = result.stability_detail
        return f"""
### 稳定性评分

| 评估项 | 得分 | 权重 | 说明 |
|--------|:----:|:----:|------|
| 结论一致性 | {score.consistency:.2f} | 50% | 多次调用主要结论的一致程度 |
| 结果可重复性 | {score.reproducibility:.2f} | 50% | 输出格式、字段、建议的稳定性 |
| **稳定性总分** | **{score.total:.2f}** | - | 影响综合得分 |

#### 评估说明

- **稳定性评估影响模型综合得分**（权重20%）
- 用于评估模型在不同调用下的输出一致性
- 一致性越高，说明模型输出越稳定可靠
"""

    def _render_time_section(self, result) -> str:
        """渲染时间评估部分（独立指标）"""
        if result.time_detail is None:
            return """**未启用时间评估**

> 说明：时间评估默认启用。如需禁用，请在配置中设置 `enable_time_evaluation = False`。
"""

        score = result.time_detail
        return f"""
### 时间评分

| 指标 | 数值 |
|------|------|
| 平均时间 | {score.avg_time:.2f} 秒/案例 |
| 最短时间 | {score.min_time:.2f} 秒 |
| 最长时间 | {score.max_time:.2f} 秒 |
| **时间总分** | **{score.total:.2f}** |

#### 评估说明

- **时间评估为独立指标**，不影响模型综合得分
- 评分标准：<=30秒得100分，30-60秒线性降分到50分，>60秒线性降分到0分
- 时间越短，说明模型响应越快，效率越高
"""

    def _render_repeat_calls_details(self, result) -> str:
        """渲染多次调用的完整结果详情"""
        if not result.case_details:
            return ""

        output = ""
        for detail in result.case_details:
            if detail.repeat_calls <= 1:
                continue

            # 一致性等级
            if detail.consistency_score >= 0.8:
                consistency_level = "高一致性"
            elif detail.consistency_score >= 0.5:
                consistency_level = "中等一致性"
            else:
                consistency_level = "低一致性"

            output += f"""
### 案例: {detail.case_id}

**调用次数**: {detail.repeat_calls}
**一致性分数**: {detail.consistency_score:.2f} ({consistency_level})

#### 所有调用结果

"""

            # 展示所有调用的完整输出
            if hasattr(detail, 'raw_results') and detail.raw_results:
                valid_output_count = 0
                for i, raw_result in enumerate(detail.raw_results, 1):
                    # 跳过空输出
                    trimmed = raw_result.strip()
                    if not trimmed or trimmed == '{}' or trimmed == '[]' or len(trimmed) < 10:
                        continue

                    valid_output_count += 1

                    # 检测输出格式并使用正确的代码块
                    if trimmed.startswith('{') or trimmed.startswith('['):
                        # JSON格式 - 使用HTML代码块，只转义HTML特殊字符
                        escaped = trimmed.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        output += f"""
##### 调用 #{i}

<pre><code class="language-json">{escaped}</code></pre>

<hr/>
"""
                    elif trimmed.startswith('```'):
                        # 已经包含代码块标记，直接输出
                        output += f"""
##### 调用 #{i}

{trimmed}

<hr/>
"""
                    else:
                        # 普通文本，使用HTML代码块
                        escaped = trimmed.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        output += f"""
##### 调用 #{i}

<pre><code class="language-text">{escaped}</code></pre>

<hr/>
"""

                # 如果没有任何有效输出
                if valid_output_count == 0:
                    output += "（所有调用输出均为空或无效）\n\n"
            else:
                output += "（原始结果不可用）\n\n"

        return output if output else "无多次调用数据"
