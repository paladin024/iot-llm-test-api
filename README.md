# 工业旋转机组故障诊断评估系统

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**版本**: 2.0.0
**更新日期**: 2025-01-11
**项目类型**: AI模型评估平台
**技术栈**: Python 3.8+, OpenAI API

---

## 目录

- [项目概述](#1-项目概述)
- [系统架构设计](#2-系统架构设计)
- [核心功能](#3-核心功能)
- [快速开始](#4-快速开始)
- [配置详解](#5-配置详解)
- [使用教程](#6-使用教程)
- [效果展示](#7-效果展示)
- [开发指南](#8-开发指南)
- [常见问题](#9-常见问题)

---

## 1. 项目概述

### 1.1 项目简介

工业旋转机组故障诊断评估系统是一个**自动化AI模型评估平台**，专门用于评估和比较多个AI视觉大模型在工业设备故障诊断任务中的表现。

**核心特点**:
- 🎯 **六维评估**: 从视觉、分析、诊断、准确性、稳定性、时间6个维度全面评估
- 📊 **PRF指标**: 自动计算Precision、Recall、F1-Score
- 🚀 **高性能**: 双层并发架构，支持多模型并行评估
- 📝 **报告生成**: 自动生成详细的Markdown评估报告
- 🔍 **视觉测试**: 自动测试模型是否支持视觉功能
- 📦 **配置集中**: 所有配置统一在`config/`目录管理
- 🔄 **重复调用**: 支持多次调用汇总，提高结果稳定性
- 📈 **稳定性评估**: 评估模型多次调用的一致性
- ⏱️ **时间评估**: 测量诊断速度
- 📁 **工作区统一**: 输入数据和输出报告集中在`workspace/`目录

### 1.2 评估体系（最新版本v2.0）

```
┌─────────────────────────────────────────────────────────┐
│                   综合评分 (100分)                       │
├─────────────────────────────────────────────────────────┤
│  视觉评估 (20%)  │  分析评估 (20%)  │  诊断评估 (20%)  │
│  ├ 特征完整性 30%  │  ├ 推理逻辑 30%   │  ├ 结论格式 15%   │
│  ├ 特征准确性 30%  │  ├ 证据充分 25%   │  ├ 故障类型 25%   │
│  ├ 特征详细度 20%  │  ├ 逻辑闭环 25%   │  ├ 严重程度 15%   │
│  ├ 图谱引用 10%   │  └ 无捏造 20%     │  ├ 建议措施 25%   │
│  └ 无臆造 10%     │                   │  ├ 唯一性 10%     │
│                  │                   │  └ 概率合理 10%   │
├─────────────────────────────────────────────────────────┤
│  准确性评估 (20%)  │  稳定性评估 (20%)  │  时间评估 (参考) │
│  ├ Precision      │  ├ 结论一致性 50%  │  ├ 平均时间     │
│  ├ Recall         │  └ 结果可重复性50%│  ├ 最长/最短    │
│  └ F1-Score       │    ├ 结构稳定性   │  └ 评分(≤30s=100)│
│                    │    ├ 字段完整性   │                │
│                    │    ├ 数值稳定性   │                │
│                    │    └ 内容相似度   │                │
└─────────────────────────────────────────────────────────┘
```

### 1.3 版本更新说明

**v2.0.0 (2025-01-11)**:
- ✨ 新增 **稳定性评估** - 评估多次调用结果的一致性和可重复性
- ✨ 新增 **时间评估** - 测量模型诊断速度
- ✨ 新增 **重复调用机制** - 支持2-3次调用并用投票法汇总结果
- 🔧 调整权重分配 - 从4维度(各25%)改为5维度(各20%)
- 🐛 修复结果汇总器优先选择完整结果的逻辑
- 🐛 修复报告中的HTML转义问题

---

## 2. 系统架构设计

### 2.1 架构4+1视图

#### 2.1.1 逻辑视图

```mermaid
graph TB
    subgraph "表现层 Presentation Layer"
        MAIN[evaluate.py<br/>配置入口]
        CLI[src/cli/main.py<br/>核心执行]
        RG[ReportGenerator<br/>报告生成]
    end

    subgraph "业务逻辑层 Business Logic Layer"
        ENGINE[EvaluationEngine<br/>评估引擎]
        VE[VisualEvaluator<br/>视觉评估器]
        AE[AnalysisEvaluator<br/>分析评估器]
        DE[DiagnosisEvaluator<br/>诊断评估器]
        ACE[AccuracyEvaluator<br/>准确性评估器]
        SE[StabilityEvaluator<br/>稳定性评估器]
        TE[TimeEvaluator<br/>时间评估器]
    end

    subgraph "服务层 Service Layer"
        MS[ModelService<br/>模型服务<br/>- API调用<br/>- 视觉测试<br/>- 重复调用]
        FS[FileService<br/>文件服务<br/>- JSON I/O<br/>- 时间戳目录]
        CS[ConfigService<br/>配置服务<br/>- 设置加载]
        RA[ResultAggregator<br/>结果汇总器<br/>- 投票法<br/>- 完整性优先]
    end

    subgraph "数据访问层 Data Access Layer"
        JSON[JSON存储<br/>- 真值标注<br/>- 配置数据]
        FILE[文件存储<br/>- 测试图片<br/>- 评估报告]
    end

    MAIN --> CLI
    CLI --> ENGINE
    ENGINE --> VE
    ENGINE --> AE
    ENGINE --> DE
    ENGINE --> ACE
    ENGINE --> SE
    ENGINE --> TE
    ENGINE --> MS
    ENGINE --> FS
    ENGINE --> CS
    ENGINE --> RA
    VE --> JSON
    FS --> FILE
    CS --> FILE
```

#### 2.1.2 实现视图

```mermaid
graph TB
    subgraph "项目结构"
        ROOT[项目根目录]

        subgraph "主程序"
            EVAL[evaluate.py<br/>EvaluationConfig配置<br/>程序入口]
        end

        subgraph "src-核心代码包"
            CLI[src/cli/main.py<br/>核心执行逻辑]
            CORE[src/core目录<br/>engine.py和coordinator.py]
            EVALUATORS[src/evaluators目录<br/>包含6个评估器]
            MODELS[src/models目录<br/>5个数据模型文件]
            REPORTS[src/reports目录<br/>generator.py]
            SERVICES[src/services目录<br/>4个服务模块]
            CONFIG[src/config目录<br/>settings.py]
            UTILS[src/utils目录<br/>text和math工具]
        end

        subgraph "tools-工具目录"
            GT[tools目录<br/>generate_ground_truth.py<br/>README.md等]
        end

        subgraph "config-配置目录"
            CFG[config目录<br/>配置文件和列表]
            KNOW[config/knowledge目录<br/>知识库JSON]
        end

        subgraph "workspace-工作区目录"
            IMG[workspace/images目录<br/>测试案例图片]
            DATA[workspace/data/ground_truth目录<br/>真值标注]
            OUTPUT[workspace/output目录<br/>时间戳和reports]
        end
    end

    EVAL --> CLI
    ROOT --> src
    ROOT --> GT
    ROOT --> CFG
    ROOT --> KNOW
    ROOT --> IMG
    ROOT --> DATA
    ROOT --> OUTPUT
```

#### 2.1.3 进程视图 - 重复调用与并发处理流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Main as evaluate.py
    participant Engine as EvaluationEngine
    participant MS as ModelService
    participant API as OpenAI API
    participant RA as ResultAggregator
    participant VE as VisualEvaluator
    participant AE as AnalysisEvaluator
    participant DE as DiagnosisEvaluator
    participant ACE as AccuracyEvaluator
    participant SE as StabilityEvaluator
    participant TE as TimeEvaluator
    participant RG as ReportGenerator

    User->>Main: 执行 python evaluate.py
    Main->>Main: 加载EvaluationConfig
    Main->>Main: 设置环境变量OPENAI_API_KEY
    Main->>Engine: run_evaluation(CONFIG)

    Note over Engine,API: 案例级并发 (max_workers)
    Engine->>Engine: 创建ThreadPoolExecutor

    par 并发处理所有案例
        Engine->>MS: call_multiple_times(model, case1, prompt, 2)
        Engine->>MS: call_multiple_times(model, case2, prompt, 2)
        Engine->>MS: call_multiple_times(model, case3, prompt, 2)
    end

    MS->>API: 第1次调用 POST /chat/completions
    API-->>MS: 结果1
    MS->>API: 第2次调用 POST /chat/completions
    API-->>MS: 结果2
    MS-->>Engine: [DiagnosisResult1, DiagnosisResult2]

    Note over Engine,RA: 结果汇总
    Engine->>RA: aggregate([result1, result2])
    RA->>RA: 多数投票法-优先完整结果
    RA-->>Engine: 汇总后的DiagnosisResult

    Note over Engine,TE: 六维度评估
    par 并发评估
        Engine->>VE: evaluate(diagnosis, ground_truth)
        Engine->>AE: evaluate(diagnosis, ground_truth)
        Engine->>DE: evaluate(diagnosis, ground_truth)
    end

    VE-->>Engine: VisualScore
    AE-->>Engine: AnalysisScore
    DE-->>Engine: DiagnosisScore

    Engine->>ACE: evaluate_batch(all_diagnoses)
    ACE-->>Engine: AccuracyScore PRF

    Engine->>SE: evaluate(all_diagnoses)
    SE-->>Engine: StabilityScore 一致性+可重复性

    Engine->>TE: evaluate_batch(all_diagnoses)
    TE-->>Engine: TimeScore 诊断速度

    Engine->>Engine: calculate_total(weights)包含稳定性20%
    Engine-->>Main: EvaluationResult

    Main->>RG: generate_single_model_report()
    RG->>RG: 保存到 workspace/output/时间戳目录/reports/
    RG-->>Main: 报告路径
    Main-->>User: 评估完成
```

#### 2.1.4 部署视图

```mermaid
graph TB
    subgraph "用户本地环境"
        WS[工作站]

        subgraph "Python 3.8+ 环境"
            VENV[虚拟环境<br/>venv/conda]
            PKGS[依赖包<br/>openai, pandas,<br/>numpy, pillow]
        end

        subgraph "应用实例"
            APP[评估系统<br/>evaluate.py + src/]
        end

        subgraph "本地存储"
            FS[文件系统<br/>config/<br/>workspace/]
        end
    end

    subgraph "云端API服务"
        API[OpenAI兼容API<br/>https://api2.aigcbest.top/v1]
    end

    WS --> VENV
    VENV --> PKGS
    PKGS --> APP
    APP --> FS
    APP -.HTTPS调用.-> API

    style WS fill:#e1f5ff
    style VENV fill:#fff4e1
    style PKGS fill:#f0ffe1
    style APP fill:#ffe1f0
    style API fill:#f0e1ff
```

### 2.2 UML 9图设计

#### 2.2.1 用例图 (Use Case Diagram)

```mermaid
graph TB
    subgraph "参与者 Actors"
        AE[算法工程师<br/>Algorithm Engineer]
        PM[项目经理<br/>Project Manager]
        DEV[开发者<br/>Developer]
        QA[质量保证<br/>QA Engineer]
    end

    subgraph "系统用例"
        UC1((配置评估))
        UC2((评估单个模型))
        UC3((批量评估多模型))
        UC4((生成对比报告))
        UC5((自定义评估权重))
        UC6((添加测试案例))
        UC7((查看评估结果))
        UC8((启用重复调用))
        UC9((查看稳定性))
        UC10((查看诊断速度))
    end

    AE --> UC2
    AE --> UC3
    AE --> UC4
    AE --> UC5
    AE --> UC8
    AE --> UC9
    AE --> UC10
    PM --> UC1
    PM --> UC3
    PM --> UC7
    PM --> UC9
    DEV --> UC6
    DEV --> UC5
    QA --> UC3
    QA --> UC7
    QA --> UC9
```

#### 2.2.2 类图 (Class Diagram)

```mermaid
classDiagram
    class EvaluationConfig {
        +str api_key
        +str api_base_url
        +int max_tokens
        +int timeout
        +int max_retries
        +int max_workers
        +int model_max_workers
        +int repeat_calls
        +bool enable_stability_evaluation
        +bool enable_time_evaluation
        +str model_list_file
        +str prompt_file
        +str images_dir
        +str ground_truth_dir
        +str output_dir
        +str knowledge_dir
        +float visual_weight
        +float analysis_weight
        +float diagnosis_weight
        +float accuracy_weight
        +float stability_weight
        +bool verbose
        +bool no_knowledge
        +bool test_vision_first
        +str models
    }

    class EvaluationEngine {
        -EvaluationConfig config
        -ModelService model_service
        -FileService file_service
        -ResultAggregator result_aggregator
        -VisualEvaluator visual_evaluator
        -AnalysisEvaluator analysis_evaluator
        -DiagnosisEvaluator diagnosis_evaluator
        -AccuracyEvaluator accuracy_evaluator
        -StabilityEvaluator stability_evaluator
        -TimeEvaluator time_evaluator
        +evaluate_model(model, cases, prompt) EvaluationResult
        +evaluate_all_models(models, cases, prompt) EvaluationResult
        -_diagnose_single_case(model_name, case, prompt) DiagnosisResult
        -_evaluate_all_cases(result, diagnoses, ground_truths)
    }

    class BaseEvaluator {
        <<abstract>>
        #config
        +evaluate(diagnosis, ground_truth)* Score
        #_check_keyword_match(text, keywords) float
        #_calculate_presence_score(text, items) float
    }

    class VisualEvaluator {
        +evaluate(diagnosis, ground_truth) VisualScore
        -_check_completeness() float
        -_check_accuracy() float
        -_check_detail() float
    }

    class AnalysisEvaluator {
        +evaluate(diagnosis, ground_truth) AnalysisScore
        -_check_logic() float
        -_check_evidence() float
        -_check_closure() float
    }

    class DiagnosisEvaluator {
        +evaluate(diagnosis, ground_truth) DiagnosisScore
        -_check_format() float
        -_check_fault_type() float
        -_check_severity() float
        -_check_suggestions() float
    }

    class AccuracyEvaluator {
        +evaluate(diagnosis, ground_truth) AccuracyScore
        +evaluate_single(diagnosis, ground_truth) CaseDetail
        +evaluate_batch(diagnoses, ground_truths) AccuracyScore
        -_calculate_confusion_matrix()
    }

    class StabilityEvaluator {
        +evaluate(diagnosis, ground_truth) StabilityScore
        -_evaluate_consistency() float
        -_evaluate_reproducibility_detailed()
        -_check_structure_stability() float
        -_check_field_completeness_detailed() float
        -_check_value_stability() float
        -_check_content_similarity() float
    }

    class TimeEvaluator {
        +evaluate(diagnosis, ground_truth) TimeScore
        +evaluate_batch(diagnoses, ground_truths) TimeScore
    }

    class ResultAggregator {
        +aggregate(results) DiagnosisResult
        -_aggregate_by_majority(results) DiagnosisResult
        -_calculate_consistency(conclusions) float
    }

    class DiagnosisResult {
        +str model
        +str case_id
        +str raw_output
        +str graph_features
        +str causal_reasoning
        +str diagnosis
        +str predicted_fault
        +str predicted_severity
        +float probability
        +Conclusion conclusions
        +int repeat_calls
        +str raw_results
        +float consistency_score
        +float diagnosis_time
        +parse_output()
    }

    class Conclusion {
        +str fault_type
        +str severity
        +float probability
        +str equipment
    }

    class EvaluationResult {
        +str model
        +str timestamp
        +int total_cases
        +float total_score
        +float visual_score
        +float analysis_score
        +float diagnosis_score
        +float accuracy_score
        +float stability_score
        +float time_score
        +VisualScore visual_detail
        +AnalysisScore analysis_detail
        +DiagnosisScore diagnosis_detail
        +AccuracyScore accuracy_detail
        +StabilityScore stability_detail
        +TimeScore time_detail
        +CaseDetail case_details
        +ErrorCase error_cases
        +calculate_total(weights)
    }

    class StabilityScore {
        +float consistency
        +float reproducibility
        +float total
        +calculate_total(weights)
    }

    class TimeScore {
        +float avg_time
        +float max_time
        +float min_time
        +float total
        +calculate_total(target_time)
    }

    EvaluationConfig --> EvaluationEngine : uses
    EvaluationEngine --> BaseEvaluator : creates
    EvaluationEngine --> ResultAggregator : creates
    EvaluationEngine --> StabilityEvaluator : creates
    EvaluationEngine --> TimeEvaluator : creates
    BaseEvaluator <|-- VisualEvaluator : extends
    BaseEvaluator <|-- AnalysisEvaluator : extends
    BaseEvaluator <|-- DiagnosisEvaluator : extends
    BaseEvaluator <|-- AccuracyEvaluator : extends
    BaseEvaluator <|-- StabilityEvaluator : extends
    BaseEvaluator <|-- TimeEvaluator : extends
    EvaluationEngine --> DiagnosisResult : creates
    ResultAggregator --> DiagnosisResult : aggregates
    DiagnosisResult --> Conclusion : contains
    EvaluationEngine --> EvaluationResult : produces
    EvaluationResult --> StabilityScore : contains
    EvaluationResult --> TimeScore : contains
```

#### 2.2.3 活动图 (Activity Diagram)

```mermaid
flowchart TD
    START([开始评估]) --> INIT[初始化EvaluationConfig<br/>repeat_calls=2]
    INIT --> SET_ENV[设置环境变量OPENAI_API_KEY]
    SET_ENV --> LOAD_CONF[加载配置文件<br/>config/config.json]

    LOAD_CONF --> LOAD_MODELS[加载模型列表<br/>config/model_list.txt]
    LOAD_MODELS --> LOAD_PROMPT[加载系统提示词<br/>config/prompt.txt]

    LOAD_PROMPT --> CHECK_KB{是否启用知识库?}
    CHECK_KB -->|是| LOAD_KB[加载config/knowledge/所有json]
    CHECK_KB -->|否| SCAN_CASES
    LOAD_KB --> MERGE_PROMPT[合并知识库到提示词]
    MERGE_PROMPT --> SCAN_CASES[扫描测试案例<br/>workspace/images/所有案例]

    SCAN_CASES --> SCAN_GT[检查真值标注<br/>workspace/data/ground_truth/标注文件]

    SCAN_GT --> CREATE_OUTPUT[创建时间戳输出目录<br/>workspace/output/时间戳目录/reports]

    CREATE_OUTPUT --> LOOP{遍历模型}

    LOOP -->|每个模型| TEST_VISION{是否测试视觉支持?}
    TEST_VISION -->|是| VISION_TEST[发送1x1像素测试请求]
    TEST_VISION -->|否| DIAGNOSE
    VISION_TEST --> VISION_CHECK{模型支持视觉?}
    VISION_CHECK -->|否| SKIP_MODEL[跳过此模型]
    VISION_CHECK -->|是| DIAGNOSE[并发诊断所有案例<br/>ThreadPoolExecutor<br/>重复调用repeat_calls次]

    DIAGNOSE --> AGGREGATE[结果汇总<br/>投票法]
    AGGREGATE --> EVAL[六维度评估<br/>Visual-Analysis-Diagnosis<br/>Accuracy-Stability-Time]
    EVAL --> CALC_TOTAL[计算加权总分<br/>包含稳定性20%]
    CALC_TOTAL --> GEN_REPORT[生成单模型报告<br/>包含稳定性/时间章节]

    SKIP_MODEL --> LOOP
    GEN_REPORT --> LOOP

    LOOP -->|所有模型完成| CHECK_MULTI{模型数量>1?}
    CHECK_MULTI -->|是| GEN_COMPARE[生成对比报告]
    CHECK_MULTI -->|否| SHOW_RESULT

    GEN_COMPARE --> SHOW_RESULT[显示评估结果排名<br/>包含稳定性对比]
    SHOW_RESULT --> END([结束])

    style INIT fill:#e1f5ff
    style DIAGNOSE fill:#fff4e1
    style AGGREGATE fill:#ffe1f0
    style EVAL fill:#f0ffe1
    style GEN_REPORT fill:#ffe1f0
    style END fill:#e1f0ff
```

#### 2.2.4 序列图 (Sequence Diagram) - 重复调用流程

```mermaid
sequenceDiagram
    participant Engine as EvaluationEngine
    participant MS as ModelService
    participant API as OpenAI API
    participant RA as ResultAggregator
    participant GT as GroundTruth

    Note over Engine,API: 重复调用案例 repeat_calls=2
    Engine->>MS: call_multiple_times(model, case, prompt, 2)

    par 第1次调用和第2次调用
        MS->>API: POST /chat/completions
        API-->>MS: DiagnosisResult1
    and
        MS->>API: POST /chat/completions
        API-->>MS: DiagnosisResult2
    end

    MS-->>Engine: [DiagnosisResult1, DiagnosisResult2]

    Note over Engine,RA: 投票汇总
    Engine->>RA: aggregate([result1, result2])

    RA->>RA: 统计故障类型投票
    RA->>RA: 选择多数结果
    RA->>RA: 优先选择完整结果-graph_features加causal_reasoning
    RA->>RA: 计算一致性分数

    RA-->>Engine: 汇总后的DiagnosisResult-consistency_score=1.0

    Note over Engine,GT: 六维度评估
    Engine->>Engine: VisualEvaluator.evaluate()
    Engine->>Engine: AnalysisEvaluator.evaluate()
    Engine->>Engine: DiagnosisEvaluator.evaluate()
    Engine->>Engine: AccuracyEvaluator.evaluate_batch()
    Engine->>Engine: StabilityEvaluator.evaluate()
    Engine->>Engine: TimeEvaluator.evaluate_batch()
```

#### 2.2.5 组件图 (Component Diagram)

```mermaid
graph TB
    subgraph "评估系统"
        EVAL[评估系统组件]

        subgraph "配置层"
            CONFIG[EvaluationConfig<br/>数据类]
        end

        subgraph "执行层"
            MAIN[evaluate.py<br/>入口]
            CLI[src/cli/main.py<br/>编排]
            ENGINE[EvaluationEngine<br/>核心引擎]
        end

        subgraph "评估层"
            VE[VisualEvaluator]
            AE[AnalysisEvaluator]
            DE[DiagnosisEvaluator]
            ACE[AccuracyEvaluator]
            SE[StabilityEvaluator]
            TE[TimeEvaluator]
        end

        subgraph "服务层"
            MS[ModelService<br/>+ 视觉测试<br/>+ 重复调用]
            FS[FileService<br/>+ 时间戳目录]
            CS[ConfigService]
            RA[ResultAggregator<br/>+ 投票法<br/>+ 完整性优先]
        end

        subgraph "报告层"
            RG[ReportGenerator<br/>Markdown报告<br/>+ 稳定性章节<br/>+ 时间章节]
        end

        CONFIG --> MAIN
        MAIN --> CLI
        CLI --> ENGINE
        ENGINE --> VE
        ENGINE --> AE
        ENGINE --> DE
        ENGINE --> ACE
        ENGINE --> SE
        ENGINE --> TE
        ENGINE --> MS
        ENGINE --> FS
        ENGINE --> CS
        ENGINE --> RA
        ENGINE --> RG
    end

    subgraph "外部依赖"
        API[OpenAI API]
        JSON[JSON文件]
        IMG[图片文件]
    end

    MS -.调用.-> API
    FS -.读取.-> JSON
    FS -.读取.-> IMG
```

#### 2.2.6 部署图 (Deployment Diagram)

```mermaid
graph TB
    subgraph "开发环境 Development"
        DEV[开发者机器]
        IDE[IDE/编辑器]
        VENV[Python虚拟环境<br/>Python 3.8+]
        APP[应用代码<br/>evaluate.py加src目录]
    end

    subgraph "运行时环境 Runtime"
        PROC[Python进程<br/>python evaluate.py<br/>repeat_calls=2]
        INST1[模型实例1<br/>ThreadPoolExecutor<br/>max_workers=5]
        INST2[模型实例2<br/>ThreadPoolExecutor<br/>max_workers=5]
        INST3[模型实例3<br/>ThreadPoolExecutor<br/>max_workers=5]
    end

    subgraph "存储 Storage"
        LOCAL[本地文件系统<br/>config目录<br/>workspace目录]
    end

    subgraph "外部服务 External Services"
        API[OpenAI兼容API<br/>https://api2.aigcbest.top/v1]
    end

    DEV --> IDE
    DEV --> VENV
    VENV --> APP
    APP --> PROC
    PROC --> INST1
    PROC --> INST2
    PROC --> INST3
    PROC --> LOCAL
    INST1 -.API调用x2.-> API
    INST2 -.API调用x2.-> API
    INST3 -.API调用x2.-> API

    style DEV fill:#e1f5ff
    style VENV fill:#fff4e1
    style APP fill:#f0ffe1
    style API fill:#ffe1f0
```

#### 2.2.7 包图 (Package Diagram)

```mermaid
graph TB
    subgraph "src"
        CLI[src.cli]
        CORE[src.core]
        EVAL[src.evaluators]
        MODELS[src.models]
        REPORTS[src.reports]
        SERVICES[src.services]
        CONFIG[src.config]
        UTILS[src.utils]
    end

    CLI --> CORE
    CLI --> SERVICES
    CLI --> REPORTS
    CORE --> EVAL
    CORE --> MODELS
    CORE --> SERVICES
    REPORTS --> MODELS
    SERVICES --> CONFIG

    EVAL --> MODELS
    EVAL --> UTILS

    style EVAL fill:#ffe1f0
    style SERVICES fill:#e1f5ff
```

#### 2.2.8 对象图 (Object Diagram)

```mermaid
graph TB
    subgraph "评估运行时对象 v2.0"
        CONFIG["配置对象<br/>EvaluationConfig<br/>repeat_calls=2<br/>max_workers=5"]

        ENGINE["评估引擎<br/>EvaluationEngine<br/>包含6个评估器"]

        MODEL_A["模型A<br/>Model<br/>name=gpt-5"]

        MODEL_B["模型B<br/>Model<br/>name=gemini-2.5-pro"]

        TESTCASE["测试案例<br/>Case<br/>案例1-汽轮机-汽封摩擦<br/>4张图片"]

        GROUND["真值标注<br/>GroundTruth<br/>汽封摩擦"]

        DIAG_A["诊断结果A<br/>DiagnosisResult<br/>汽封摩擦<br/>一致性1.0"]

        DIAG_B["诊断结果B<br/>DiagnosisResult<br/>汽封摩擦<br/>一致性1.0"]

        AGGREGATED["汇总结果<br/>DiagnosisResult<br/>调用2次<br/>一致性1.0"]

        STABILITY["稳定性评分<br/>StabilityScore<br/>一致性100.0<br/>可重复性85.0<br/>总分92.5"]

        TIMING["时间评分<br/>TimeScore<br/>平均45.2秒<br/>总分85.0"]

        RESULT["评估结果<br/>EvaluationResult<br/>综合得分81.5"]

        REPORT["评估报告<br/>gpt-5_评估报告.md<br/>输出目录reports"]
    end

    CONFIG --> ENGINE
    ENGINE --> MODEL_A
    ENGINE --> MODEL_B
    MODEL_A --> TESTCASE
    TESTCASE --> GROUND
    MODEL_A --> DIAG_A
    MODEL_A --> DIAG_B
    DIAG_A --> AGGREGATED
    DIAG_B --> AGGREGATED
    AGGREGATED --> STABILITY
    AGGREGATED --> TIMING
    ENGINE --> RESULT
    RESULT --> REPORT
```

#### 2.2.9 状态图 (State Diagram) - 重复调用评估流程

```mermaid
stateDiagram-v2
    [*] --> 初始化: 启动程序
    初始化 --> 配置加载: 读取EvaluationConfig<br/>repeat_calls=2
    配置加载 --> 准备就绪: 加载完成

    准备就绪 --> 模型评估: 开始评估模型
    模型评估 --> 视觉测试: 可选(test_vision_first=true)
    视觉测试 --> 诊断中: 视觉支持
    视觉测试 --> 跳过模型: 视觉不支持

    state 诊断中 {
        [*] --> 第1次调用: 发送API请求
        第1次调用 --> 第2次调用: 收到结果1
        第2次调用 --> 结果汇总: 收到结果2
        结果汇总 --> [*]: 汇总完成
    }

    诊断中 --> 评估中: 汇总完成
    评估中 --> 稳定性评估: 基础评估完成
    稳定性评估 --> 时间评估: 稳定性评估完成
    时间评估 --> 完成: 所有评估完成

    跳过模型 --> 完成: 记录错误

    完成 --> 生成报告: 保存报告
    生成报告 --> 模型评估: 下一模型

    模型评估 --> [*]: 所有模型完成
    生成报告 --> [*]: 单模型结束
```

---

## 3. 核心功能

### 3.1 双层并发架构

系统实现了**两层并发机制**以最大化评估效率:

```mermaid
graph LR
    subgraph "第一层: 模型级并发"
        M1[模型1]
        M2[模型2]
        M3[模型3]
    end

    subgraph "第二层: 案例级并发"
        C1[案例1]
        C2[案例2]
        C3[案例3]
        C4[案例4]
        C5[案例5]
    end

    M1 --> C1
    M1 --> C2
    M1 --> C3
    M2 --> C4
    M2 --> C5
    M3 --> C1
    M3 --> C2
```

**并发计算公式**:
```
最大并发API调用数 = model_max_workers × max_workers × repeat_calls

示例配置:
- model_max_workers = 3 (同时评估3个模型)
- max_workers = 5 (每个模型同时处理5个案例)
- repeat_calls = 2 (每个案例调用2次)
- 最大并发 = 3 × 5 × 2 = 30个API调用
```

### 3.2 重复调用与结果汇总

当启用重复调用时(`repeat_calls > 1`)，系统会：

```mermaid
flowchart TD
    START([评估案例]) --> CALLS[重复调用N次]
    CALLS --> R1[调用1: DiagnosisResult]
    CALLS --> R2[调用2: DiagnosisResult]
    CALLS --> RN[调用N: DiagnosisResult]

    R1 --> COLLECT[收集所有结果]
    R2 --> COLLECT
    RN --> COLLECT

    COLLECT --> VOTE[投票汇总多数投票法]
    VOTE --> CHECK{有完整结果?}
    CHECK -->|是| COMPLETE[优先选择graph_features和causal_reasoning完整的结果]
    CHECK -->|否| RANDOM[随机选择多数结果]

    COMPLETE --> CALC[计算一致性分数]
    RANDOM --> CALC

    CALC --> FINAL[返回汇总结论<br/>repeat_calls=N<br/>raw_results=所有结果<br/>consistency_score=x.x]
    FINAL --> END([完成])
```

**汇总策略** (`src/services/result_aggregator.py`):
1. **多数投票**: 选择出现最多的故障类型
2. **完整性优先**: 在相同投票数的结果中，优先选择包含完整`graph_features`和`causal_reasoning`的结果
3. **一致性计算**: 基于投票比例计算一致性分数(0-1)

### 3.3 稳定性评估

`StabilityEvaluator` 评估模型多次调用的一致性和可重复性：

**子指标**:
- **结论一致性 (50%)**: 多次调用故障类型的一致程度
- **结果可重复性 (50%)**:
  - 结构稳定性 (25%): 输出格式的一致性
  - 字段完整性 (25%): 关键字段的完整性
  - 数值稳定性 (25%): severity和probability的一致性
  - 内容相似度 (25%): 建议措施的文本相似度

**评分标准**:
- 一致性 >= 75%: 80-99分
- 一致性 >= 50%: 60-79分
- 一致性 < 50%: 0-59分

### 3.4 时间评估

`TimeEvaluator` 测量模型的诊断速度：

**评分标准**:
- ≤ 30秒: 100分
- 30-60秒: 线性降分到50分
- 60秒: 线性降分到0分

**注意**: 时间评估为**参考指标**，不影响总分。

### 3.5 视觉支持测试

在发送完整请求前，系统可以测试模型是否支持视觉功能:

```mermaid
flowchart TD
    START([评估模型]) --> CHECK{是否启用<br/>视觉测试?}
    CHECK -->|否| DIAGNOSE[直接诊断]
    CHECK -->|是| CACHE{缓存存在?}

    CACHE -->|是| USE_CACHE[使用缓存结果]
    CACHE -->|否| SEND_TEST[发送1x1像素<br/>测试请求]

    SEND_TEST --> TEST_RESULT{测试结果}
    TEST_RESULT -->|supports_vision=true| DIAGNOSE
    TEST_RESULT -->|supports_vision=false| SKIP[跳过模型]
    TEST_RESULT -->|错误| LOG_WARN[记录警告<br/>仍尝试诊断]

    LOG_WARN --> DIAGNOSE

    USE_CACHE --> CACHE_CHECK{缓存结果?}
    CACHE_CHECK -->|支持| DIAGNOSE
    CACHE_CHECK -->|不支持| SKIP
```

### 3.6 完整评估标准

本章节详细说明所有评估维度的打分标准，便于理解和使用。

#### 3.6.1 评估维度总览

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        综合评分体系 (总分 100分)                       │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐        │
│  │  视觉评估 (20%)   │  │  分析评估 (20%)   │  │  诊断评估 (20%)   │        │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘        │
│                                                                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐        │
│  │  准确性 (20%)    │  │  稳定性 (20%)    │  │  时间评估 (参考) │        │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘        │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

**总分计算公式**:
```
综合得分 = 视觉 × 20% + 分析 × 20% + 诊断 × 20% + 准确性 × 20% + 稳定性 × 20%
时间得分 = 独立指标，不参与总分计算
```

---

#### 3.6.2 视觉评估 (Visual Evaluation) - 权重 20%

**评估目标**: 评估模型是否正确提取了振动频谱图中的关键特征信息。

| 子指标 | 权重 | 评估内容 | 打分标准 |
|--------|:----:|----------|----------|
| **特征完整性** | 30% | 是否提取了所有关键特征 | 完整提取100分，每缺1项扣20分 |
| **特征准确性** | 30% | 提取的特征是否准确 | 完全准确100分，部分准确50-80分，错误0-30分 |
| **特征详细度** | 20% | 特征描述的详细程度 | 非常详细100分，一般70分，简单40分，过于简单0-20分 |
| **图谱引用** | 10% | 是否正确引用图谱信息 | 正确引用100分，部分引用50分，未引用0分 |
| **无臆造特征** | 10% | 是否编造不存在的特征 | 无臆造100分，有臆造0分 |

**关键特征清单**:
- 频域特征: 工频(1X)、2X、3X、高次谐波
- 幅值特征: 通频值、各频率幅值、幅值变化趋势
- 相位特征: 相位值、相位稳定性、相位变化
- 波形特征: 波形形状、波形畸变、调制特征
- 趋势特征: 随时间变化的趋势

---

#### 3.6.3 分析评估 (Analysis Evaluation) - 权重 20%

**评估目标**: 评估模型的因果推理逻辑是否严谨、证据是否充分。

| 子指标 | 权重 | 评估内容 | 打分标准 |
|--------|:----:|----------|----------|
| **推理逻辑** | 30% | 因果推理的逻辑性 | 逻辑严密100分，逻辑基本合理70分，逻辑有缺陷40分，逻辑混乱0-20分 |
| **证据充分性** | 25% | 是否有充分的图谱证据支撑 | 证据充分100分，证据一般70分，证据不足40分，无证据0分 |
| **逻辑闭环** | 25% | 分析是否形成完整闭环 | 形成闭环100分，基本闭环70分，未闭环40分，严重脱节0-20分 |
| **无捏造事实** | 20% | 是否编造不存在的分析内容 | 无捏造100分，有捏造0分 |

**评估要点**:
- 特征与故障之间的因果关系是否明确
- 证据链是否完整（特征→现象→原因）
- 是否排除其他可能的故障类型
- 分析是否符合振动诊断理论

---

#### 3.6.4 诊断评估 (Diagnosis Evaluation) - 权重 20%

**评估目标**: 评估诊断结论的格式规范性、内容准确性和建议可行性。

| 子指标 | 权重 | 评估内容 | 打分标准 |
|--------|:----:|----------|----------|
| **结论格式** | 15% | JSON格式是否规范 | 完全规范100分，基本规范70分，不规范40分，无法解析0分 |
| **故障类型** | 25% | 故障类型是否正确 | 完全正确100分，同类别70分，错误0分 |
| **严重程度** | 15% | 严重程度判断是否合理 | 完全合理100分，基本合理70分，不合理40分，严重不合理0分 |
| **建议措施** | 25% | 建议是否具体可行 | 非常可行具体100分，基本可行70分，笼统模糊40分，无建议0分 |
| **唯一性** | 10% | 结论是否唯一明确 | 唯一明确100分，存在歧义50分，多处矛盾0分 |
| **概率合理** | 10% | 概率值是否在合理范围 | 合理(0-100)100分，不合理0分 |

**严重程度标准**:
- **高危**: 需要立即停机检修
- **严重**: 需要尽快安排检修
- **中等**: 需要在下次检修时处理
- **轻微**: 可以继续运行，需关注

---

#### 3.6.5 准确性评估 (Accuracy Evaluation) - 权重 20%

**评估目标**: 通过混淆矩阵计算 PRF 指标，量化诊断准确性。

**计算公式**:
```
Precision (精确率) = TP / (TP + FP) × 100%
  - 正确预测为正类的比例
  - 反映"诊断为某种故障时确实是该故障"的概率

Recall (召回率) = TP / (TP + FN) × 100%
  - 正确预测出的正类占所有正类的比例
  - 反映"该故障被正确诊断出来"的概率

F1-Score = 2 × (Precision × Recall) / (Precision + Recall)
  - Precision 和 Recall 的调和平均
  - 综合反映诊断性能
```

**混淆矩阵定义**:
- **TP (True Positive)**: 故障类型正确
- **FP (False Positive)**: 故障类型错误（误报）
- **FN (False Negative)**: 未给出诊断结论（漏报）

**打分标准**: 直接使用 F1-Score 作为准确性得分（0-100分）。

---

#### 3.6.6 稳定性评估 (Stability Evaluation) - 权重 20%

**评估目标**: 评估模型多次调用时输出的一致性和可重复性。

| 子指标 | 权重 | 评估内容 | 打分标准 |
|--------|:----:|----------|----------|
| **结论一致性** | 50% | 多次调用故障类型的一致程度 | 一致性≥75%: 80-100分<br/>一致性≥50%: 60-79分<br/>一致性<50%: 0-59分 |
| **结果可重复性** | 50% | 输出格式、字段、建议的稳定性 | 见下方详细标准 |

**结论一致性打分**:
```
一致性比例 = 相同故障类型次数 / 总调用次数

一致性比例     得分
1.0 (100%)     100分
0.75-0.99      80-99分 (线性插值)
0.50-0.74      60-79分 (线性插值)
< 0.50         0-59分 (线性插值)
```

**结果可重复性打分** (4个子指标各25%):

| 子指标 | 打分标准 |
|--------|----------|
| **结构稳定性** (25%) | JSON格式100分，非JSON50分，无法解析0分 |
| **字段完整性** (25%) | 所有字段完整100分，缺1字段50分，缺2字段0分 |
| **数值稳定性** (25%) | severity和probability完全一致100分，部分一致50分，完全不一致0分 |
| **内容相似度** (25%) | 建议措施文本相似度≥80%: 80-100分<br/>相似度≥50%: 50-79分<br/>相似度<50%: 0-49分 |

---

#### 3.6.7 时间评估 (Time Evaluation) - 参考指标

**评估目标**: 测量模型的诊断速度，作为参考指标不参与总分计算。

**计算方法**:
```
平均时间 = 所有案例诊断时间总和 / 案例数量
最长时间 = max(所有案例诊断时间)
最短时间 = min(所有案例诊断时间)
```

**打分标准** (线性递减):
```
诊断时间          得分
≤ 30秒           100分
30-60秒          100 → 50分 (线性)
60-90秒          50 → 0分 (线性)
> 90秒           0分
```

**公式**:
```
若 t ≤ 30秒: score = 100
若 30 < t ≤ 60秒: score = 100 - (t - 30) × 50/30
若 60 < t ≤ 90秒: score = 50 - (t - 60) × 50/30
若 t > 90秒: score = 0
```

---

#### 3.6.8 评估流程示意

```
┌─────────────────────────────────────────────────────────────────┐
│                      单个案例评估流程                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  AI模型输出                                                      │
│      ↓                                                          │
│  ┌─────────────────────────────────────────────────────┐       │
│  │              VisualEvaluator (20%)                  │       │
│  │  ┌────────┬────────┬────────┬────────┬────────┐    │       │
│  │  │完整性30%│准确性30%│详细度20%│引用10%│无臆造10%   │    │       │
│  │  └────────┴────────┴────────┴────────┴────────┘    │       │
│  └─────────────────────────────────────────────────────┘       │
│      ↓                                                          │
│  ┌─────────────────────────────────────────────────────┐       │
│  │             AnalysisEvaluator (20%)                 │       │
│  │  ┌────────┬────────┬────────┬────────┐            │       │
│  │  │逻辑30% │证据25%│闭环25% │无捏造20%│            │       │
│  │  └────────┴────────┴────────┴────────┘            │       │
│  └─────────────────────────────────────────────────────┘       │
│      ↓                                                          │
│  ┌─────────────────────────────────────────────────────┐       │
│  │            DiagnosisEvaluator (20%)                │       │
│  │  ┌────────┬──────┬──────┬──────┬────────┬──────┐  │       │
│  │  │格式15%│类型25%│严重15%│建议25%│唯一10%│概率10%│  │       │
│  │  └────────┴──────┴──────┴──────┴────────┴──────┘  │       │
│  └─────────────────────────────────────────────────────┘       │
│      ↓                                                          │
│  ┌─────────────────────────────────────────────────────┐       │
│  │           AccuracyEvaluator (20%)                   │       │
│  │     PRF指标: Precision, Recall, F1-Score            │       │
│  └─────────────────────────────────────────────────────┘       │
│      ↓                                                          │
│  ┌─────────────────────────────────────────────────────┐       │
│  │          StabilityEvaluator (20%)                   │       │
│  │  ┌──────────────────┬──────────────────┐             │       │
│  │  │ 结论一致性 50%    │ 可重复性 50%     │             │       │
│  │  └──────────────────┴──────────────────┘             │       │
│  └─────────────────────────────────────────────────────┘       │
│      ↓                                                          │
│  ┌─────────────────────────────────────────────────────┐       │
│  │              TimeEvaluator (参考)                    │       │
│  │           平均时间、最长、最短、得分                │       │
│  └─────────────────────────────────────────────────────┘       │
│      ↓                                                          │
│  加权总分 = Σ(各维度得分 × 权重)                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

#### 3.6.9 配置权重示例

**示例1: 五维度均衡配置** (默认配置)
```python
visual_weight: float = 0.20      # 视觉评估
analysis_weight: float = 0.20     # 分析评估
diagnosis_weight: float = 0.20    # 诊断评估
accuracy_weight: float = 0.20     # 准确性评估
stability_weight: float = 0.20    # 稳定性评估
```

**示例2: 快速评估配置** (不启用稳定性)
```python
visual_weight: float = 0.25      # 视觉评估
analysis_weight: float = 0.25     # 分析评估
diagnosis_weight: float = 0.25    # 诊断评估
accuracy_weight: float = 0.25     # 准确性评估
stability_weight: float = 0.00     # 不使用
enable_stability_evaluation: bool = False
```

**示例3: 强调准确性配置**
```python
visual_weight: float = 0.15      # 视觉评估
analysis_weight: float = 0.15     # 分析评估
diagnosis_weight: float = 0.15     # 诊断评估
accuracy_weight: float = 0.40      # 准确性 (提高权重)
stability_weight: float = 0.15     # 稳定性评估
```

---

## 4. 快速开始

### 4.1 安装

```bash
# 克隆项目
cd /path/to/workspace
git clone <repository-url>
cd gpt_test_api

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 4.2 配置

编辑 `evaluate.py` 文件顶部的 `EvaluationConfig`:

```python
@dataclass
class EvaluationConfig:
    # API配置
    api_key: str = "sk-your-api-key-here"  # 修改为你的API密钥
    api_base_url: str = "https://api2.aigcbest.top/v1"

    # 并发配置
    max_workers: int = 5          # 每个模型同时处理的案例数
    model_max_workers: int = 3    # 同时评估的模型数

    # 重复调用配置
    repeat_calls: int = 2         # 重复调用次数 (1=不重复, 2或3=启用)

    # 稳定性评估配置
    enable_stability_evaluation: bool = True  # 是否启用稳定性评估

    # 时间评估配置
    enable_time_evaluation: bool = True  # 是否启用时间评估
    time_target: float = 30.0            # 目标时间（秒）

    # 路径配置（默认已配置好，通常不需要修改）
    images_dir: str = "workspace/images"              # 测试图片目录
    ground_truth_dir: str = "workspace/data/ground_truth"  # 真值标注目录
    output_dir: str = "workspace/output"              # 输出报告目录
    knowledge_dir: str = "config/knowledge"          # 知识库目录

    # 其他配置保持默认即可...
```

### 4.3 运行

```bash
# 方式1: 使用Makefile
make run

# 方式2: 直接运行
python evaluate.py

# 方式3: 使用Python模块
python -m src.cli.main
```

### 4.4 输出

```
workspace/output/
└── 20250111_093744/              # 执行时间戳目录
    └── reports/
        ├── gpt-5_评估报告.md
        ├── gemini-2.5-pro_评估报告.md
        └── 模型对比报告.md
```

---

## 5. 配置详解

### 5.1 完整配置示例

编辑 `evaluate.py` 中的 `EvaluationConfig` 类:

```python
@dataclass
class EvaluationConfig:
    # =============================================================================
    # API配置
    # =============================================================================
    api_key: str = "sk-your-api-key"           # API密钥（必需）
    api_base_url: str = "https://api2.aigcbest.top/v1"  # API地址
    max_tokens: int = 4096                       # 最大token数
    timeout: int = 180                            # API超时时间（秒）
    max_retries: int = 2                           # 失败重试次数

    # =============================================================================
    # 并发配置
    # =============================================================================
    max_workers: int = 5                           # 案例并发数
    model_max_workers: int = 3                     # 模型并发数

    # =============================================================================
    # 重复调用配置（提高结果稳定性）
    # =============================================================================
    repeat_calls: int = 2  # 重复调用次数：1=不重复，2或3=启用重复调用
    # 注意：启用多次调用会增加API使用量和执行时间
    # - 1次: 快速评估，成本低
    # - 2次: 标准评估，平衡成本和稳定性
    # - 3次: 完整评估，最高稳定性

    # =============================================================================
    # 稳定性评估配置（影响总分）
    # =============================================================================
    enable_stability_evaluation: bool = True  # 是否启用稳定性评估
    stability_consistency_weight: float = 0.50  # 结论一致性权重
    stability_reproducibility_weight: float = 0.50  # 结果可重复性权重

    # =============================================================================
    # 时间评估配置（独立指标，不影响总分）
    # =============================================================================
    enable_time_evaluation: bool = True  # 是否启用时间评估
    time_target: float = 30.0  # 目标时间（秒），<=30秒得100分

    # =============================================================================
    # 路径配置
    # =============================================================================
    config_file: str = "config/config.json"             # 配置文件路径
    model_list_file: str = "config/model_list.txt"       # 模型列表文件
    prompt_file: str = "config/prompt.txt"               # 提示词文件
    images_dir: str = "workspace/images"                     # 测试案例图片目录
    ground_truth_dir: str = "workspace/data/ground_truth"   # 真值标注目录
    output_dir: str = "workspace/output"                     # 输出目录
    knowledge_dir: Optional[str] = "config/knowledge"     # 知识库目录（None=禁用）

    # =============================================================================
    # 评估维度权重（总和=1.0）
    # =============================================================================
    visual_weight: float = 0.20     # 视觉评估权重
    analysis_weight: float = 0.20   # 分析评估权重
    diagnosis_weight: float = 0.20  # 诊断评估权重
    accuracy_weight: float = 0.20   # 准确性评估权重
    stability_weight: float = 0.20  # 稳定性评估权重

    # =============================================================================
    # 视觉评估子权重
    # =============================================================================
    visual_completeness_weight: float = 0.30    # 特征完整性
    visual_accuracy_weight: float = 0.30        # 特征准确性
    visual_detail_weight: float = 0.20           # 特征详细度
    visual_reference_weight: float = 0.10        # 图谱引用
    visual_no_fabrication_weight: float = 0.10    # 无臆造

    # =============================================================================
    # 分析评估子权重
    # =============================================================================
    analysis_logic_weight: float = 0.30          # 推理逻辑
    analysis_evidence_weight: float = 0.25       # 证据充分性
    analysis_closure_weight: float = 0.25        # 逻辑闭环
    analysis_no_fabrication_weight: float = 0.20   # 无捏造

    # =============================================================================
    # 诊断评估子权重
    # =============================================================================
    diagnosis_format_weight: float = 0.15        # 结论格式
    diagnosis_fault_type_weight: float = 0.25    # 故障类型
    diagnosis_severity_weight: float = 0.15      # 严重程度
    diagnosis_suggestions_weight: float = 0.25   # 建议措施
    diagnosis_uniqueness_weight: float = 0.10    # 唯一性
    diagnosis_probability_weight: float = 0.10   # 概率合理

    # =============================================================================
    # 其他配置
    # =============================================================================
    verbose: bool = False                        # 是否显示详细日志
    no_knowledge: bool = False                    # 是否禁用知识库
    test_vision_first: bool = True                 # 是否先测试视觉支持

    # =============================================================================
    # 直接指定模型列表（可选）
    # =============================================================================
    models: Optional[List[str]] = None           # 如 ["gpt-5", "gemini-2.5-pro"]
```

### 5.2 配置场景示例

#### 场景1: 快速评估（低成本）

```python
# 单次调用，不评估稳定性
repeat_calls: int = 1
enable_stability_evaluation: bool = False
enable_time_evaluation: bool = False

# 重新分配权重（4个维度）
visual_weight: float = 0.25
analysis_weight: float = 0.25
diagnosis_weight: float = 0.25
accuracy_weight: float = 0.25
stability_weight: float = 0.0  # 不使用
```

#### 场景2: 标准评估（推荐）

```python
# 2次调用，启用稳定性评估
repeat_calls: int = 2
enable_stability_evaluation: bool = True
enable_time_evaluation: bool = True

# 5个维度，各20%
visual_weight: float = 0.20
analysis_weight: float = 0.20
diagnosis_weight: float = 0.20
accuracy_weight: float = 0.20
stability_weight: float = 0.20
```

#### 场景3: 高质量评估（高成本）

```python
# 3次调用，完整评估
repeat_calls: int = 3
enable_stability_evaluation: bool = True
enable_time_evaluation: bool = True

# API使用量 = 3倍
# 评估时间 = 3倍
# 但结果最稳定可靠
```

---

## 6. 使用教程

### 6.1 基本使用流程

```bash
# 步骤1: 准备数据
# - workspace/images/ 目录包含测试案例图片
# - workspace/data/ground_truth/ 目录包含真值标注

# 步骤2: 配置模型列表
cat > config/model_list.txt << EOF
gpt-5
o3-high
gemini-2.5-pro
EOF

# 步骤3: 运行评估
python evaluate.py

# 输出示例:
# ============================================================
# 工业旋转机组故障诊断评估系统 v2.0
# ============================================================
#
# [1/9] 加载配置...
#     API密钥: sk-rX88n0...cWpOrPc
#     API地址: https://api2.aigcbest.top/v1
#     重复调用: 2次
#     稳定性评估: 启用
#     时间评估: 启用
#
# [2/9] 初始化输出目录...
#     报告目录: workspace/output/20250111_093744/reports
#
# [3/9] 加载模型列表...
#     找到 3 个模型
#       1. gpt-5
#       2. o3-high
#       3. gemini-2.5-pro
#
# ...
#
# 正在评估模型: gpt-5
# ----------------------------------------
# 案例 案例1-汽轮机-汽封摩擦 开始 2 次重复调用
#   调用1: 23.1秒
#   调用2: 22.0秒
#   汇总完成: 一致性分数=1.00, 总耗时=45.1秒
# ✓ 报告已生成: workspace/output/20250111_093744/reports/gpt-5_评估报告.md
#
# ============================================================
# 评估完成!
# ============================================================
# 总模型数: 3
# 案例总数: 3
#
# 结果排名:
#   1. gpt-5: 81.50 分 (视觉: 78.30, 分析: 83.10, 诊断: 79.20, 准确性: 85.40, 稳定性: 92.50)
#   2. o3-high: 78.30 分 (视觉: 75.20, 分析: 81.40, 诊断: 77.80, 准确性: 80.90, 稳定性: 88.00)
#   3. gemini-2.5-pro: 75.80 分 (视觉: 72.10, 分析: 79.50, 诊断: 74.30, 准确性: 79.30, 稳定性: 85.20)
#
# 报告保存位置: workspace/output/20250111_093744/reports
# ============================================================
```

### 6.2 高级用法

#### 6.2.1 只评估特定模型

编辑 `evaluate.py`:

```python
# 直接指定模型列表，覆盖model_list.txt
models: Optional[List[str]] = ["gpt-5", "o3-high"]  # 只评估这两个模型
```

#### 6.2.2 禁用知识库

```python
no_knowledge: bool = True  # 跳过知识库加载
```

#### 6.2.3 调整并发参数

```python
max_workers: int = 10          # 增加案例并发数
model_max_workers: int = 5    # 增加模型并发数
```

**注意**: 并发数过高可能导致API限流(429错误)，建议从小到大逐步调整。

#### 6.2.4 自动生成真值标注（v3.0）

系统提供 AI 辅助工具（v3.0），可自动生成真值标注文件，减少人工标注工作量。

**v3.0 新增功能**:
- ✅ **标注质量自动评分** - 多维度质量评分（完整性、一致性、具体性、有效性），A-F等级
- ✅ **标注模板管理** - 支持创建和管理标注模板，快速填充常见设备类型
- ✅ **标注版本控制** - 完整的版本历史跟踪，支持查看版本列表、恢复历史版本
- ✅ **多模型对比生成** - 使用多个AI模型对比生成，自动选择最佳质量结果
- ✅ **Excel双向导入** - 支持从Excel文件导入标注数据（反向导入）
- ✅ **JSON批量导入** - 支持从外部JSON文件批量导入标注数据

#### 基本使用

```bash
# 设置API密钥
export OPENAI_API_KEY=your_api_key

# 运行真值标注生成工具（生成所有案例的标注）
python tools/generate_ground_truth.py
```

#### 增量模式（只生成新案例）

```bash
# 只处理没有标注文件的案例
python tools/generate_ground_truth.py --incremental
```

#### 交互式审核模式

```bash
# 启动交互式审核界面
python tools/generate_ground_truth.py --review
```

**审核操作**:
- `a` 或 `y` - 通过审核，标记为已审核
- `r` - 重新生成当前标注
- `e` - 编辑当前标注（支持编辑故障类型、严重程度、诊断推理）
- `s` - 跳过当前标注
- `q` - 退出审核模式

#### 导出为Excel

```bash
# 导出所有标注为Excel格式
python tools/generate_ground_truth.py --export

# 指定输出路径
python tools/generate_ground_truth.py --export --excel-path custom/path.xlsx
```

**Excel文件包含3个工作表**:
- **真值标注** - 所有标注的详细数据
- **统计** - 总体统计信息（总数、已审核数、未审核数）
- **设备统计** - 按设备类型分组的统计

#### 批量修改

```bash
# 批量修改所有标注
# 示例：统一修改严重程度为"中"
python tools/generate_ground_truth.py --batch-modify "严重程度=中"
```

#### 高级功能

```bash
# 列出所有可用模板
python tools/generate_ground_truth.py --list-templates

# 应用模板到指定案例
python tools/generate_ground_truth.py --apply-template "案例1-汽轮机-汽封摩擦" "汽轮机-通用"

# 启用版本控制生成标注
python tools/generate_ground_truth.py --enable-versioning

# 查看指定案例的版本历史
python tools/generate_ground_truth.py --versions "案例1-汽轮机-汽封摩擦"

# 恢复到指定版本
python tools/generate_ground_truth.py --restore "案例1-汽轮机-汽封摩擦" 1

# 使用多个AI模型对比生成（自动选择最佳结果）
python tools/generate_ground_truth.py --multi-model

# 从Excel导入标注
python tools/generate_ground_truth.py --import-excel ~/Desktop/labels.xlsx

# 从JSON文件导入
python tools/generate_ground_truth.py --import-json ~/external_labels.json
```

**工作流程**:

```
┌─────────────────────────────────────────────────────────────┐
│                    真值标注生成流程 (v3.0)                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. 扫描 workspace/images/ 获取所有案例目录                  │
│     [增量模式: 跳过已有标注文件的案例]                         │
│            ↓                                               │
│  2. 解析案例名称 (案例1-汽轮机-汽封摩擦)                    │
│     → 提取设备类型、故障类型                                 │
│            ↓                                               │
│  3. 加载相关知识库 (config/knowledge/)                      │
│            ↓                                               │
│  4. 编码图片为base64                                        │
│            ↓                                               │
│  5. 构建AI提示词 (包含知识库上下文)                          │
│            ↓                                               │
│  6. 调用AI视觉模型分析                                      │
│     [多模型模式: 使用多个模型对比生成]                        │
│            ↓                                               │
│  7. 解析AI返回的JSON结果                                    │
│            ↓                                               │
│  8. 自动质量评分（v3.0新增）                                │
│            ↓                                               │
│  9. 保存到 workspace/data/ground_truth/                     │
│            ↓                                               │
│  10. [可选] 交互式审核                                      │
│     - 通过审核 / 重新生成 / 编辑 / 跳过                       │
│            ↓                                               │
│  11. [可选] 导出为Excel                                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**输出格式**（v3.0）:

生成的JSON文件包含以下字段：

```json
{
  "case_id": "案例1-汽轮机-汽封摩擦",
  "fault_type": "汽封摩擦",
  "severity": "中",
  "ground_truth_features": [
    "振动通频值趋势存在同步波动现象",
    "1X幅值趋势有同样波动特征",
    "相位基本稳定"
  ],
  "diagnostic_reasoning": "从图谱特征来看，...",
  "suggestions": [
    "建议停机检查汽封间隙",
    "调整轴系对中"
  ],
  "generated_at": "2025-01-10T15:30:00",
  "generator_model": "gpt-4o",
  "image_count": 3,

  // v3.0 新增字段
  "quality_score": {
    "total": 85.5,
    "grade": "A",
    "dimensions": {
      "completeness": 90.0,
      "consistency": 85.0,
      "specificity": 82.0,
      "validity": 85.0
    },
    "evaluated_at": "2025-01-10T15:30:00"
  },
  "version": 1,
  "reviewed": false,
  "reviewer": null,
  "reviewed_at": null
}
```

**质量评分等级**:
- **A级** (90-100分): 优秀
- **B级** (80-89分): 良好
- **C级** (70-79分): 中等
- **D级** (60-69分): 及格
- **F级** (<60分): 不及格

**注意事项**:

- ⚠️ **API成本**: 每个案例需要一次API调用，请注意使用成本
- 👁️ **人工审核**: 生成的内容需要人工审核和修改，确保准确性
- 📚 **知识库质量**: 生成质量取决于知识库的完整性和准确性
- 🖼️ **图片质量**: 图片清晰度会影响AI分析效果
- 📊 **Excel功能**: 需要安装 pandas 和 openpyxl 库

**更多详细信息**: 请参阅 [tools/README.md](tools/README.md)

---

## 7. 效果展示

### 7.1 单模型评估报告示例（v2.0）

```markdown
# 模型评估报告 - gpt-5

**生成时间**: 2025-01-11 09:37:44
**案例总数**: 3

---

## 1. 总体评分

| 指标 | 得分 |
|------|------|
| **综合得分** | **81.50** |
| 视觉提取得分 | 78.30 |
| 分析推理得分 | 83.10 |
| 诊断质量得分 | 79.20 |
| 准确性得分 | 85.40 |
| 稳定性得分 | 92.50 |
| 时间得分 | 85.00 |

---

## 2. 稳定性评估

### 稳定性评分

| 评估项 | 得分 | 权重 | 说明 |
|--------|:----:|:----:|------|
| 结论一致性 | 100.00 | 50% | 多次调用主要结论的一致程度 |
| 结果可重复性 | 85.00 | 50% | 输出格式、字段、建议的稳定性 |
| **稳定性总分** | **92.50** | - | **影响综合得分** |

#### 评估说明
- 稳定性评估为影响综合得分的维度（权重20%）
- 用于评估模型在不同调用下的输出一致性
- 一致性越高，说明模型输出越稳定可靠

### 可重复性详细评分

| 子指标 | 得分 |
|--------|:----:|
| 结构稳定性 | 90.00 |
| 字段完整性 | 85.00 |
| 数值稳定性 | 80.00 |
| 内容相似度 | 85.00 |

---

## 3. 时间评估

| 指标 | 数值 |
|------|------|
| 平均时间 | 45.20 秒 |
| 最长时间 | 52.10 秒 |
| 最短时间 | 38.30 秒 |
| **时间得分** | **85.00** |

**说明**: 时间评估为参考指标，不影响综合得分

---

## 4. 多次调用详情

### 案例: 案例1-汽轮机-汽封摩擦

**调用次数**: 2
**一致性分数**: 1.00 (高一致性)

#### 所有调用结果

##### 调用 #1
```json
{
  "graph_features": [...],
  "causal_reasoning": [...],
  "diagnosis": {
    "fault_type": "汽封摩擦",
    "severity": "中"
  }
}
```

##### 调用 #2
```json
{
  "graph_features": [...],
  "causal_reasoning": [...],
  "diagnosis": {
    "fault_type": "汽封摩擦",
    "severity": "中"
  }
}
```

---

## 5. PRF指标

| 指标 | 数值 |
|------|------|
| Precision (精确率) | 88.89% |
| Recall (召回率) | 100.00% |
| F1-Score | 94.12% |
| 正确数量 | 3/3 |

---

## 6. 案例详情

| 案例 | 视觉 | 分析 | 诊断 | 准确性 | 一致性 | 总评 |
|------|:----:|:----:|:----:|:------:|:------:|:----:|
| 案例1-汽轮机-汽封摩擦 (2次调用) | 75.0 | 88.0 | 82.0 | ✓ | 1.00 | 81.7 |
| 案例3-压缩机-断叶片 (2次调用) | 82.5 | 84.0 | 79.0 | ✓ | 1.00 | 81.8 |
| 案例5-压缩机-临界响应大+不平衡+摩擦 (2次调用) | 77.4 | 83.3 | 79.6 | ✓ | 0.67 | 80.1 |
```

### 7.2 模型对比报告示例（v2.0）

```markdown
# 模型对比报告

**生成时间**: 2025-01-11 09:37:44
**模型数量**: 3
**案例总数**: 3

---

## 1. 综合排名

| 排名 | 模型 | 综合得分 | 视觉 | 分析 | 诊断 | 准确性 | 稳定性 |
|:----:|------|:--------:|:----:|:----:|:----:|:------:|:------:|
| 1 | gpt-5 | **81.50** | 78.3 | 83.1 | 79.2 | 85.4 | 92.5 |
| 2 | o3-high | **78.30** | 75.2 | 81.4 | 77.8 | 80.9 | 88.0 |
| 3 | gemini-2.5-pro | **75.80** | 72.1 | 79.5 | 74.3 | 79.3 | 85.2 |

---

## 2. 稳定性对比

| 模型 | 结论一致性 | 结果可重复性 | 稳定性总分 |
|------|:---------:|:-----------:|:---------:|
| gpt-5 | 100.00 | 85.00 | 92.50 |
| o3-high | 95.00 | 81.00 | 88.00 |
| gemini-2.5-pro | 90.00 | 80.40 | 85.20 |

---

## 3. 结论

1. **最佳模型**: gpt-5 (综合得分: 81.50)
   - 准确性: F1-Score = 94.12%
   - 稳定性: 92.50分（最高）
   - 正确数量: 3/3

2. **稳定性分析**: gpt-5在多次调用中表现出最高的一致性，结果可靠稳定

3. **推荐使用**:
   - **强烈推荐 gpt-5**: 各项指标均表现优秀，稳定性最高
```

---

## 8. 开发指南

### 8.1 项目结构

```
gpt_test_api/
├── evaluate.py                 # 主入口 - 包含EvaluationConfig
├── setup.py                   # 包安装脚本
├── Makefile                    # 构建脚本
├── requirements.txt            # Python依赖
├── CLAUDE.md                   # AI助手上下文文档
├── README.md                   # 项目文档（本文件）
├── config/                     # 配置目录
│   ├── config.json            # 配置文件（可选）
│   ├── model_list.txt         # 模型列表
│   ├── prompt.txt             # 系统提示词
│   ├── knowledge/             # 知识库JSON文件
│   │   └── ...
│   └── universal_evaluation_config.yaml  # 通用评估框架配置
├── src/                        # 核心代码包
│   ├── cli/
│   │   └── main.py            # 核心执行逻辑
│   ├── core/
│   │   ├── engine.py          # 评估引擎
│   │   └── coordinator.py     # 诊断协调器
│   ├── evaluators/            # 评估器
│   │   ├── base.py            # 基类
│   │   ├── visual_evaluator.py
│   │   ├── analysis_evaluator.py
│   │   ├── diagnosis_evaluator.py
│   │   ├── accuracy_evaluator.py
│   │   ├── stability_evaluator.py  # 稳定性评估器
│   │   └── time_evaluator.py       # 时间评估器
│   ├── models/                # 数据模型
│   │   ├── case.py            # Case, GroundTruth
│   │   ├── diagnosis.py       # DiagnosisResult, Conclusion
│   │   ├── evaluation.py      # EvaluationResult
│   │   ├── score.py           # 各维度Score类
│   │   └── model.py           # Model
│   ├── reports/               # 报告生成
│   │   └── generator.py
│   ├── services/              # 服务层
│   │   ├── model_service.py   # ModelService + 视觉测试 + 重复调用
│   │   ├── file_service.py    # FileService + 时间戳目录
│   │   ├── config_service.py  # ConfigService
│   │   └── result_aggregator.py  # 结果汇总器
│   ├── config/                # 配置模块
│   │   └── settings.py
│   └── utils/                 # 工具类
│       ├── text_utils.py
│       └── math_utils.py
├── tools/                      # 工具目录
│   ├── generate_ground_truth.py  # v3.0 真值标注生成工具
│   └── README.md              # 工具文档
└── workspace/                  # 工作区目录
    ├── images/                # 测试案例图片
    │   ├── 案例1-汽轮机-汽封摩擦/
    │   └── ...
    ├── data/
    │   └── ground_truth/      # 真值标注JSON文件
    └── output/                # 输出目录
        └── YYYYMMDD_HHMMSS/   # 时间戳目录
            └── reports/       # 评估报告
                ├── gpt-5_评估报告.md
                └── 模型对比报告.md
```

### 8.2 添加新的评估维度

1. 创建Score模型 (`src/models/score.py`):
```python
@dataclass
class CustomScore:
    total: float = 0.0
    # 添加你的评分字段
    field1: float = 0.0
    field2: float = 0.0

    def calculate_total(self, weights=None):
        w = weights or {"field1": 0.5, "field2": 0.5}
        self.total = self.field1 * w["field1"] + self.field2 * w["field2"]
        return self.total
```

2. 创建评估器 (`src/evaluators/custom_evaluator.py`):
```python
from .base import BaseEvaluator
from ..models.score import CustomScore

class CustomEvaluator(BaseEvaluator):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.weights = config.get("custom_weights", {}) if config else {}

    def evaluate(self, diagnosis, ground_truth):
        score = CustomScore()
        # 实现评估逻辑
        score.field1 = self._check_something(diagnosis, ground_truth)
        score.field2 = self._check_other(diagnosis, ground_truth)
        score.calculate_total(self.weights)
        return score
```

3. 注册评估器 (`src/evaluators/__init__.py`)

4. 更新引擎和配置

### 8.3 代码规范

- 使用类型注解
- 遵循PEP 8规范
- 文档字符串使用Google风格
- 最大行长度: 100字符

---

## 9. 常见问题

### Q1: 如何调整并发数避免API限流?

从保守设置开始，逐步增加:

```python
# 保守配置（推荐）
max_workers: int = 3
model_max_workers: int = 1
repeat_calls: int = 1  # 不重复调用

# 中等配置
max_workers: int = 5
model_max_workers: int = 3
repeat_calls: int = 2  # 2次重复

# 激进配置
max_workers: int = 10
model_max_workers: int = 5
repeat_calls: int = 2  # 2次重复
```

**计算实际并发**: `最大并发 = max_workers × model_max_workers × repeat_calls`

### Q2: 如何选择重复调用次数?

| 次数 | 适用场景 | API成本 | 结果稳定性 |
|:----:|---------|:-------|:----------|
| 1 | 快速测试、成本敏感 | 1x | 基础 |
| 2 | 标准评估（推荐） | 2x | 较高 |
| 3 | 高质量评估 | 3x | 最高 |

### Q3: 稳定性评分如何影响总分?

稳定性评估是5个评估维度之一，默认权重20%：
```python
visual_weight: float = 0.20
analysis_weight: float = 0.20
diagnosis_weight: float = 0.20
accuracy_weight: float = 0.20
stability_weight: float = 0.20  # 影响总分

total = visual × 0.20 + analysis × 0.20 + diagnosis × 0.20 + accuracy × 0.20 + stability × 0.20
```

### Q4: 时间评估是否影响总分?

**不影响**。时间评估仅作为参考指标，用于比较模型速度，不参与总分计算。

### Q5: 如何查看每次调用的详细结果?

单模型评估报告中的"多次调用详情"章节会展示：
- 每次调用的完整原始输出
- 一致性分数
- 汇总过程

### Q6: 如何只评估某个模型?

方式1 - 修改`evaluate.py`:
```python
models: Optional[List[str]] = ["gpt-5"]  # 只评估gpt-5
```

方式2 - 修改`model_list.txt`:
```
gpt-5
```

---

**文档版本**: v2.0
**最后更新**: 2025-01-11
**维护者**: AI Team
