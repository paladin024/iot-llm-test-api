"""诊断结果数据模型"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict
from datetime import datetime
import re
import json


@dataclass
class Conclusion:
    """单个诊断结论"""
    fault_type: str = ""           # 故障类型
    severity: str = ""             # 严重程度
    probability: float = 0.0       # 概率 (0-1)
    equipment: str = ""            # 设备信息


@dataclass
class DiagnosisResult:
    """模型诊断结果"""
    model: str
    case_id: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    # 原始输出
    raw_output: str = ""

    # 解析后的结构化数据
    graph_features: str = ""      # 图谱特征部分
    causal_reasoning: str = ""    # 因果链推理部分
    diagnosis: str = ""           # 诊断结论部分
    suggestions: str = ""         # 建议措施部分

    # 提取的关键信息（保留向后兼容）
    predicted_fault: str = ""
    predicted_severity: str = ""
    probability: Optional[float] = None

    # 多结论支持
    conclusions: List[Conclusion] = field(default_factory=list)  # 所有可能的结论

    # 多次调用支持（新增）
    repeat_calls: int = 1  # 调用次数
    raw_results: Optional[List[str]] = None  # 原始输出列表（保存所有调用的结果）
    consistency_score: float = 0.0  # 多次调用的一致性分数（0-1）

    # 诊断时间（新增）
    diagnosis_time: float = 0.0  # 诊断耗时（秒）

    def parse_output(self) -> bool:
        """解析模型原始输出，提取结构化信息

        支持格式：
        1. JSON格式 (优先)
        2. Markdown格式
        """
        # 首先尝试JSON格式解析
        if self._try_parse_json():
            return True

        # JSON解析失败，使用Markdown格式解析
        return self._parse_markdown()

    def _try_parse_json(self) -> bool:
        """尝试解析JSON格式"""
        text = self.raw_output.strip()

        # 尝试提取JSON部分（处理前后可能有额外文字的情况）
        json_start = text.find('{')
        json_end = text.rfind('}') + 1

        if json_start < 0 or json_end <= json_start:
            return False  # 没有JSON结构

        json_str = text[json_start:json_end]

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError:
            return False  # JSON解析失败

        # 检查是否是有效的诊断JSON格式
        if not isinstance(data, dict):
            return False

        # 检查是否包含关键诊断字段
        if "conclusions" not in data and "graph_features" not in data:
            return False

        # 解析JSON内容
        self._parse_json_content(data)

        # 从JSON中提取关键信息
        self._extract_key_info_from_json(data)

        return True

    def _parse_json_content(self, data: dict):
        """解析JSON内容到各个字段"""
        import logging
        logger = logging.getLogger(__name__)

        # 解析诊断结论
        conclusions = data.get("conclusions", [])
        if conclusions:
            diag_lines = []
            for i, c in enumerate(conclusions, 1):
                prob = c.get("probability", 0)
                equipment = c.get("equipment", "")
                severity = c.get("severity", "")
                fault_type = c.get("fault_type", "")
                diag_lines.append(f"结论{i}（{prob}%）：{equipment} - {fault_type}")
                diag_lines.append(f"  严重程度：{severity}")

            summary = data.get("summary", "")
            if summary:
                diag_lines.append(f"\n总结：{summary}")

            self.diagnosis = "\n".join(diag_lines)

        # 解析图谱特征
        graph_features = data.get("graph_features", [])
        gf_len = len(graph_features) if graph_features else 0
        logger.debug(f"解析 graph_features: 类型={type(graph_features)}, 长度={gf_len}")
        if graph_features:
            feature_lines = []
            for f in graph_features:
                type_str = f.get("type", "")
                desc = f.get("description", "")
                img_ref = f.get("image_ref", "")
                feature_lines.append(f"- {type_str}: {desc} [{img_ref}]")
            self.graph_features = "\n".join(feature_lines)
            logger.debug(f"  解析后的 graph_features 长度: {len(self.graph_features)}")
        else:
            logger.debug("  graph_features 为空或未找到")

        # 解析因果链推理
        causal_reasoning = data.get("causal_reasoning", {})
        cr_empty = len(causal_reasoning) == 0 if isinstance(causal_reasoning, dict) else False
        logger.debug(f"解析 causal_reasoning: 类型={type(causal_reasoning)}, 是否为空={cr_empty}")
        if causal_reasoning:
            initial = causal_reasoning.get("initial_state", "")
            process_list = causal_reasoning.get("process", [])
            final = causal_reasoning.get("final_result", "")

            parts = []
            if initial:
                parts.append(f"初始状态: {initial}")
            if process_list:
                if isinstance(process_list, list):
                    process_str = " → ".join(str(p) for p in process_list)
                else:
                    process_str = str(process_list)
                parts.append(f"推理过程: {process_str}")
            if final:
                parts.append(f"最终结果: {final}")

            self.causal_reasoning = "\n".join(parts)
            logger.debug(f"  解析后的 causal_reasoning 长度: {len(self.causal_reasoning)}")
        else:
            logger.debug("  causal_reasoning 为空或未找到")

        # 解析建议措施
        suggestions = data.get("suggestions", {})
        if suggestions:
            suggest_lines = ["运行建议："]

            operation = suggestions.get("operation", {})
            if operation:
                shutdown = "是" if operation.get("shutdown_required") else "否"
                risk = operation.get("risk_level", "")
                points = operation.get("operation_points", "")
                prep = operation.get("preparation", "")
                suggest_lines.extend([
                    f"- 是否需要停机：{shutdown}",
                    f"- 风险等级：{risk}",
                    f"- 操作要点：{points}",
                    f"- 检修准备：{prep}"
                ])

            suggest_lines.append("\n检修建议：")

            maintenance = suggestions.get("maintenance", {})
            if maintenance:
                key_parts = maintenance.get("key_parts", "")
                content = maintenance.get("content", "")
                improvement = maintenance.get("improvement", "")
                prevention = maintenance.get("prevention", "")
                suggest_lines.extend([
                    f"- 重点部位：{key_parts}",
                    f"- 检修内容：{content}",
                    f"- 改造建议：{improvement}",
                    f"- 预防措施：{prevention}"
                ])

            self.suggestions = "\n".join(suggest_lines)

    def _extract_key_info_from_json(self, data: dict):
        """从JSON数据中提取关键信息"""
        conclusions = data.get("conclusions", [])
        if conclusions:
            # 清空现有结论列表
            self.conclusions.clear()

            # 解析所有结论
            for c in conclusions:
                fault_type = c.get("fault_type", "")
                severity = c.get("severity", "")
                equipment = c.get("equipment", "")
                prob = c.get("probability", 0)

                # 如果是百分比，转换为0-1
                if prob > 1:
                    prob = prob / 100

                conclusion = Conclusion(
                    fault_type=fault_type,
                    severity=severity,
                    probability=prob,
                    equipment=equipment
                )
                self.conclusions.append(conclusion)

            # 按概率排序
            self.conclusions.sort(key=lambda x: x.probability, reverse=True)

            # 保留向后兼容：设置主要结论（概率最高的）
            if self.conclusions:
                primary = self.conclusions[0]
                self.predicted_fault = primary.fault_type
                self.predicted_severity = primary.severity
                self.probability = primary.probability

    def _parse_markdown(self) -> bool:
        """解析Markdown格式

        改进：即使没有明确的章节标题，也尝试从全文提取关键信息
        """
        lines = self.raw_output.split("\n")
        current_section = None
        section_content = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 识别章节
            if "诊断结论" in line or "1. 诊断结论" in line:
                if current_section:
                    self._assign_section(current_section, "\n".join(section_content))
                current_section = "diagnosis"
                section_content = []
            elif "图谱特征" in line or "2. 图谱特征" in line:
                if current_section:
                    self._assign_section(current_section, "\n".join(section_content))
                current_section = "graph_features"
                section_content = []
            elif "因果链" in line or "3. 因果链" in line:
                if current_section:
                    self._assign_section(current_section, "\n".join(section_content))
                current_section = "causal_reasoning"
                section_content = []
            elif "建议措施" in line or "4. 建议措施" in line:
                if current_section:
                    self._assign_section(current_section, "\n".join(section_content))
                current_section = "suggestions"
                section_content = []
            else:
                section_content.append(line)

        # 处理最后一个章节
        if current_section:
            self._assign_section(current_section, "\n".join(section_content))

        # 提取关键信息（总是尝试提取，即使没有章节）
        self._extract_key_info()

        # 尝试从原始输出中提取多结论
        self._extract_multiple_conclusions()

        # 至少提取到故障类型才算成功
        return bool(self.predicted_fault or self.conclusions)

    def _assign_section(self, section: str, content: str):
        """分配内容到对应章节"""
        if section == "graph_features":
            self.graph_features = content
        elif section == "causal_reasoning":
            self.causal_reasoning = content
        elif section == "diagnosis":
            self.diagnosis = content
        elif section == "suggestions":
            self.suggestions = content

    def _extract_key_info(self):
        """提取关键信息"""
        # 在整个原始输出中查找，不仅限于diagnosis部分
        full_text = self.raw_output

        # 提取故障类型 - 使用多种模式尝试
        self.predicted_fault = self._extract_fault_type(full_text)

        # 提取严重程度
        self.predicted_severity = self._extract_severity(full_text)

        # 提取概率
        self.probability = self._extract_probability(full_text)

    def _extract_fault_type(self, text: str) -> str:
        """使用多种模式提取故障类型

        按优先级尝试多种模式，分数越高优先级越高
        支持JSON格式："fault_type": "转子不平衡"
        支持Markdown格式：故障类型：[XXX故障]
        支持o3-high格式：故障类型：不平衡类-转子叶片损伤/平衡块脱落（突发性不平衡）
        """
        # 排除词 - 不应作为故障类型开头的词
        exclude_prefixes = ['该', '是', '存在', '设备', '机组', '系统', '分析', '显示', '发现',
                           '具有', '表现出', '表现为', '典型', '明显', '可能', '疑似', '的', '为',
                           '组', '征', '现', '中', '有', '排除']

        # 按优先级排序的模式列表 (分数越高越优先)
        patterns = [
            # 150分: JSON格式 "fault_type": "转子不平衡" (最高优先级)
            (r'"fault_type"\s*:\s*"([^"]{2,20}?)"', 150),
            # 115分: Markdown格式 "故障类型：[不平衡类-转子叶片损伤断裂、进异物]"
            (r'故障类型[：:]\s*\[([^\]]+?)\]', 115),
            # 110分: o3-high纯文本格式 "故障类型：不平衡类-转子叶片损伤/平衡块脱落（突发性不平衡）"
            (r'故障类型[：:]\s*([^，,。\n]+?)(?:\s*[（\(][^）\)]*[）\)]|$|，|。)', 110),
            # 105分: Markdown格式 "结论A（95%）：[XXX + 突发不平衡]"
            (r'结论[ ABC]?\[?\d+%\]?\]?[）\)]?\[?\s*[^\]]*?([^\]]+?故障)[^\]]*?\]', 105),
            # 100分: "故障类型：突发性不平衡类故障"
            (r'故障类型[：:]\s*([^，,。\n：:\[\]]{2,12}?故障)', 100),
            # 95分: "结论A（100%）：XXX故障" 或 "结论（100%）：XXX故障"
            (r'结论[ ABC]?[（\(]?\d+%\)?[）\)]?[：:]\s*([^，,。\n：:]{2,12}?故障)', 95),
            # 90分: "诊断为：突发性不平衡类故障" (有冒号)
            (r'诊断为[：:]\s*([^，,。\n：:]{2,12}?故障)', 90),
            # 90分: "判断为：突发性不平衡类故障" (有冒号)
            (r'判断为[：:]\s*([^，,。\n：:]{2,12}?故障)', 90),
            # 85分: "诊断为 突发性不平衡类故障" (无冒号，但后面有逗号/句号，空格可选)
            (r'诊断为\s*([^，,。\n：:]{2,12}?故障)[，,。\n]', 85),
            # 85分: "判断为 突发性不平衡类故障" (无冒号，但后面有逗号/句号，空格可选)
            (r'判断为\s*([^，,。\n：:]{2,12}?故障)[，,。\n]', 85),
            # 80分: "属于/是/为：XXX故障"
            (r'(?:属于|是|为)[：:]\s*([^，,。\n：:]{2,12}?故障)', 80),
            # 60分: 诊断为 XXX (无故障后缀，空格可选)
            (r'诊断为\s*([^，,。\n：:]{2,12}?)[，,。\n]', 60),
            # 60分: 判断为 XXX (无故障后缀，空格可选)
            (r'判断为\s*([^，,。\n：:]{2,12}?)[，,。\n]', 60),
            # 50分: 存在/表现为/发生 XXX故障
            (r'(?:存在|表现为|具有|发生|引起)\s*([^该是存在设备机组系统分析显示发现具有表现出为典型明显可能疑似组的，,。\n：:]{2,12}?故障)', 50),
            # 40分: 智能文本查找 - 匹配标点或空白后的故障
            (r'[，,。\n\s：:]+([^该是存在设备机组系统分析显示发现具有表现出为典型明显可能疑似组的，,。\n：:]{2,12}?故障)', 40),
            # 20分: 纯文本查找（最低优先级）- 任何以故障结尾的词
            (r'([^，,。\n：:]{2,12}?故障)', 20),
        ]

        import re
        best_match = ""
        best_score = 0

        for pattern, score in patterns:
            match = re.search(pattern, text)
            if match:
                fault = match.group(1).strip()

                # 清理Markdown方括号
                fault = fault.strip('[]')

                # 清理前缀分类（如"不平衡类-转子不平衡" -> "转子不平衡"）
                fault = re.sub(r'^[^\]]+?[:：]\s*', '', fault)  # 移除"分类名:"
                fault = re.sub(r'^[^-]+?[-—]\s*', '', fault)   # 移除"分类名-"

                # 清理可能残留的前缀字符（以防万一）
                fault = re.sub(r'^[:：\s]+', '', fault)

                # 清理结尾的标点符号
                fault = re.sub(r'[，。、,.;：:\]]+$', '', fault)

                # 如果没有"故障"后缀，添加它
                if fault and not fault.endswith('故障'):
                    fault = fault + '故障'

                # 检查是否以排除词开头
                invalid_start = False
                for prefix in exclude_prefixes:
                    if fault.startswith(prefix):
                        invalid_start = True
                        break

                # 只返回合理的结果（2-15个字符，Markdown格式可能更长）
                if 2 <= len(fault) <= 15 and not invalid_start:
                    if score > best_score:
                        best_match = fault
                        best_score = score

        return best_match

    def _extract_severity(self, text: str) -> str:
        """使用多种模式提取严重程度

        支持JSON格式："severity": "高"
        支持Markdown格式：严重程度：[高]
        """
        patterns = [
            # JSON格式: "severity": "高" (最高优先级)
            r'"severity"\s*:\s*"([低中高])"',
            # JSON格式: "severity": "高"
            r'"severity"\s*:\s*"([低中高])"',
            # Markdown格式: "严重程度：[高]"
            r'严重程度[：:]\s*\[([低中高])\]',
            # Markdown格式: "严重度：[中]"
            r'严重度[：:]\s*\[([低中高])\]',
            # 模式1: "严重程度：中"
            r'严重程度[：:]\s*([低中高])',
            # 模式2: "严重度：中"
            r'严重度[：:]\s*([低中高])',
            # 模式3: "等级：中"
            r'等级[：:]\s*([低中高])',
            # 模式4: "程度：中"
            r'程度[：:]\s*([低中高])',
            # 模式5: 英文 "Severity: 高"
            r'(?:Severity|severity)[：:]\s*([低中高]|low|medium|high)',
            # 模式6: 直接查找低/中/高后面跟程度相关的词
            r'([低中高])\s*(?:程度|等级|级别)',
        ]

        import re
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                severity = match.group(1).strip('[]')  # 清理方括号
                # 处理英文
                if severity == 'low':
                    return '低'
                elif severity == 'medium':
                    return '中'
                elif severity == 'high':
                    return '高'
                elif severity in ['低', '中', '高']:
                    return severity

        return ""

    def _extract_probability(self, text: str) -> float:
        """使用多种模式提取概率

        支持JSON格式："probability": 85
        支持Markdown格式：结论 A（概率 95%）
        """
        patterns = [
            # JSON格式: "probability": 85 (最高优先级)
            r'"probability"\s*:\s*(\d+)',
            # Markdown格式: "结论 A（概率 95%）"
            r'结论[^（\n]*[（\(]\s*概率\s+(\d+)%\s*[）\)]',
            # Markdown格式: "结论A[95%]"
            r'结论[ ABC]?\[?\s*(\d+)%\s*\]?',
            # 模式1: "结论 A（100%）"
            r'结论[^（\n]*[（\(]?(\d+)%[）\)]?',
            # 模式2: "结论A(100%)"
            r'结论[ ABC]?[（\(]?(\d+)%[）\)]?',
            # 模式3: 任何"XXX%"后面跟故障类型的
            r'(\d+)%[^，,。\n]{0,20}?故障',
        ]

        import re
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    prob = float(match.group(1))
                    # JSON格式概率已经是0-100，需要转换为0-1
                    if prob > 1:
                        return prob / 100
                    return prob
                except (ValueError, IndexError):
                    continue

        return None

    def _extract_multiple_conclusions(self):
        """从原始输出中提取多个结论

        支持多种格式，采用更宽松的匹配策略
        """
        text = self.raw_output
        import re
        import logging
        logger = logging.getLogger(__name__)

        # 如果已经有结论（从JSON解析），则跳过
        if self.conclusions:
            logger.info(f"已有JSON解析的结论: {[c.fault_type for c in self.conclusions]}")
            return

        logger.info(f"开始提取多结论，原始输出长度: {len(text)}")

        # 策略：查找所有可能包含故障类型的模式
        found_conclusions = []

        # 模式1：查找编号列表（1. 2. 3. 或 ① ② ③ 或 一 二 三）
        # 改进：不强制要求"故障"后缀，支持更多故障类型词汇
        numbered_pattern = r'^\s*([0-9]+|[①②③④⑤⑥⑦⑧⑨]|[一二三])\s*[.、.．、，\s]+([^\n]{4,100}?(?:故障|断裂|磨损|不平衡|摩擦|弯曲|位移|喘振|振荡|不对中|脉动))'
        for match in re.finditer(numbered_pattern, text, re.MULTILINE):
            fault_text = match.group(2).strip()
            # 清理故障类型 - 移除后面的标点和说明
            fault_text = re.sub(r'[，。、;；：:].*$', '', fault_text)
            fault_text = fault_text.strip()
            if fault_text and len(fault_text) >= 2:
                found_conclusions.append({
                    'fault_type': fault_text,
                    'probability': 0.8,
                    'severity': self.predicted_severity or '',
                    'equipment': ''
                })
                logger.debug(f"编号模式匹配: {fault_text}")

        # 模式2：查找"结论A/B/C"或"结论1/2/3"（更宽松）
        # 改进：支持概率标注，如"结论1（80%）：XXX"
        conclusion_pattern = r'结论\s*([A-C]|[0-9]+|[①②③])\s*[（\(]?\d*%\s*[）\)]?\s*[：:：]?\s*([^\n]{4,100}?(?:故障|断裂|磨损|不平衡|摩擦|弯曲|位移|喘振|振荡|不对中|脉动))'
        for match in re.finditer(conclusion_pattern, text):
            fault_text = match.group(2).strip()
            # 清理故障类型
            fault_text = re.sub(r'[，。、;；：:].*$', '', fault_text)
            fault_text = fault_text.strip()
            if fault_text and len(fault_text) >= 2:
                found_conclusions.append({
                    'fault_type': fault_text,
                    'probability': 0.9,
                    'severity': self.predicted_severity or '',
                    'equipment': ''
                })
                logger.debug(f"结论模式匹配: {fault_text}")

        # 模式3：查找"可能原因1/2/3"（更宽松）
        possible_pattern = r'可能原因\s*([0-9]+)\s*[：:：]?\s*([^\n]{4,100}?(?:故障|断裂|磨损|不平衡|摩擦|弯曲|位移|喘振|振荡|不对中|脉动))'
        for match in re.finditer(possible_pattern, text):
            fault_text = match.group(2).strip()
            # 清理故障类型
            fault_text = re.sub(r'[，。、;；：:].*$', '', fault_text)
            fault_text = fault_text.strip()
            if fault_text and len(fault_text) >= 2:
                found_conclusions.append({
                    'fault_type': fault_text,
                    'probability': 0.7,
                    'severity': self.predicted_severity or '',
                    'equipment': ''
                })
                logger.debug(f"可能原因模式匹配: {fault_text}")

        # 模式4（新增）：查找 "1. 故障类型：XXX" 或 "故障类型1：XXX"
        fault_type_pattern = r'(?:故障类型|诊断结论|诊断结果)\s*[:：]?\s*([0-9]+|[①②③]|[A-C])\s*[:：]?\s*([^\n]{2,30}?(?:故障|断裂|磨损|不平衡|摩擦|弯曲|位移|喘振|振荡|不对中|脉动))'
        for match in re.finditer(fault_type_pattern, text):
            fault_text = match.group(2).strip()
            # 清理故障类型
            fault_text = re.sub(r'[，。、;；：:].*$', '', fault_text)
            fault_text = fault_text.strip()
            if fault_text and len(fault_text) >= 2:
                found_conclusions.append({
                    'fault_type': fault_text,
                    'probability': 0.85,
                    'severity': self.predicted_severity or '',
                    'equipment': ''
                })
                logger.debug(f"故障类型模式匹配: {fault_text}")

        # 模式5（新增）：更宽松的fallback模式 - 查找所有包含故障关键词的行
        # 这个模式会在前面所有模式都失败时使用，用于捕获非标准格式
        if not found_conclusions:
            logger.debug("前4个模式未匹配到结论，尝试fallback模式")
            # 查找所有包含故障类型关键词的行
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                # 检查行中是否包含故障关键词
                for keyword in ['故障', '断裂', '磨损', '不平衡', '摩擦', '弯曲', '位移', '喘振', '振荡', '不对中', '脉动']:
                    if keyword in line:
                        # 尝试提取故障类型
                        # 查找关键词前后的内容
                        import re as re_module
                        # 尝试多种方式提取
                        patterns = [
                            # 关键词在开头
                            rf'^([^\d{{}}\[\s]+?{keyword})',
                            # 关键词在结尾
                            rf'({keyword}[^\s，。、;；：:]+)',
                            # 关键词在中间
                            rf'([^\s]+?{keyword}[^\s，。、;；：:]*)',
                        ]
                        for p in patterns:
                            match = re_module.search(p, line)
                            if match:
                                fault_text = match.group(1).strip()
                                # 清理
                                fault_text = re_module.sub(r'[，。、;；：:]*$', '', fault_text)
                                fault_text = fault_text.strip()
                                if fault_text and len(fault_text) >= 2:
                                    found_conclusions.append({
                                        'fault_type': fault_text,
                                        'probability': 0.6,  # lower confidence
                                        'severity': self.predicted_severity or '',
                                        'equipment': ''
                                    })
                                    logger.debug(f"Fallback模式匹配: {fault_text} (关键词: {keyword})")
                                    break  # 找到一个就跳出内层循环
                        # 如果这行已经找到故障类型，跳出关键词循环
                        if found_conclusions and found_conclusions[-1]['fault_type'] in line:
                            break

        logger.info(f"共找到 {len(found_conclusions)} 个原始结论")
        for i, c in enumerate(found_conclusions, 1):
            logger.info(f"  原始结论{i}: {c['fault_type']} (概率: {c['probability']})")

        # 如果找到了多个结论，使用它们
        if found_conclusions:
            # 去重（使用语义匹配，相同故障类型只保留概率最高的）
            unique_conclusions = {}
            for c in found_conclusions:
                fault = c['fault_type']
                # 标准化故障类型用于去重比较
                normalized = self._normalize_fault_simple(fault)

                # 如果标准化后的故障类型已存在，比较概率
                if normalized in unique_conclusions:
                    if c['probability'] > unique_conclusions[normalized]['probability']:
                        unique_conclusions[normalized] = c
                        logger.debug(f"去重: 替换 '{normalized}' 的低概率版本")
                else:
                    unique_conclusions[normalized] = c

            # 清空现有结论并使用提取到的结论
            self.conclusions.clear()
            for c in unique_conclusions.values():
                self.conclusions.append(Conclusion(
                    fault_type=c['fault_type'],
                    severity=c['severity'],
                    probability=c['probability'],
                    equipment=c['equipment']
                ))

            # 按概率排序
            self.conclusions.sort(key=lambda x: x.probability, reverse=True)

            # 使用第一个结论作为主要结论
            if self.conclusions:
                primary = self.conclusions[0]
                if not self.predicted_fault:
                    self.predicted_fault = primary.fault_type
                if not self.predicted_severity:
                    self.predicted_severity = primary.severity
                if self.probability is None:
                    self.probability = primary.probability

            logger.info(f"提取到 {len(self.conclusions)} 个结论: {[c.fault_type for c in self.conclusions]}")
        elif not self.conclusions and self.predicted_fault:
            # 如果没有找到多个结论，但有单个故障类型，创建单个结论
            self.conclusions.append(Conclusion(
                fault_type=self.predicted_fault,
                severity=self.predicted_severity or '',
                probability=self.probability if self.probability else 1.0,
                equipment=''
            ))
            logger.info(f"使用单个结论: {self.predicted_fault}")

    def _normalize_fault_simple(self, fault: str) -> str:
        """简单的故障类型标准化（用于去重）

        将相似的故障类型映射到同一个标准名称
        """
        # 移除"故障"后缀
        fault_clean = fault.replace('故障', '').strip()

        # 标准化映射
        mappings = {
            # 断叶片相关
            '断叶片': '断叶片',
            '叶片断裂': '断叶片',
            '叶片损伤': '断叶片',
            '叶片损伤断裂': '断叶片',
            '转子叶片损伤断裂': '断叶片',
            '转子叶片断裂': '断叶片',

            # 不平衡相关
            '转子不平衡': '不平衡',
            '质量不平衡': '不平衡',
            '突发性不平衡': '不平衡',
            '突发不平衡': '不平衡',
            '渐变不平衡': '不平衡',

            # 摩擦相关
            '汽封摩擦': '摩擦',
            '动静摩擦': '摩擦',
            '径向摩擦': '摩擦',
            '动静碰摩': '摩擦',
            '碰摩': '摩擦',

            # 弯曲相关
            '轴弯曲': '弯曲',
            '转子弯曲': '弯曲',
            '转子热弯曲': '弯曲',
            '热弯曲': '弯曲',

            # 喘振相关
            '喘振': '喘振',
            '旋转失速': '喘振',

            # 不对中相关
            '不对中': '不对中',
            '转子不对中': '不对中',
            '对中不良': '不对中',

            # 油膜振荡相关
            '油膜振荡': '油膜振荡',
            '油膜涡动': '油膜振荡',

            # 其他
            '轴向位移': '轴向位移',
            '气流压力脉动': '气流压力脉动',
            '密封环磨损': '密封环磨损',
        }

        # 尝试精确匹配
        if fault_clean in mappings:
            return mappings[fault_clean]

        # 尝试部分匹配
        for key, value in mappings.items():
            if key in fault_clean or fault_clean in key:
                return value

        # 如果没有匹配，返回原值（移除"故障"后缀）
        return fault_clean
