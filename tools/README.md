# Tools 目录

本目录包含项目辅助工具。

## 真值标注自动生成工具 v3.0

`generate_ground_truth.py` - 基于AI视觉分析自动生成故障诊断真值标注文件

### 功能特性

#### 核心功能（v2.0）
- ✅ **自动生成真值标注** - 使用AI视觉模型分析振动频谱图像，结合知识库自动生成标准格式的真值标注JSON文件
- ✅ **增量更新** - 只生成新的案例，跳过已存在的标注文件
- ✅ **批量修改** - 支持批量修改已有标注（如统一修改严重程度）
- ✅ **交互式审核界面** - 提供CLI审核界面，支持通过、重新生成、编辑等操作
- ✅ **导出为Excel** - 将标注导出为Excel格式，包含多个工作表（主表、统计、设备分类）

#### v3.0 新增功能
- ✅ **标注质量自动评分** - 自动对标注进行多维度质量评分（完整性、一致性、具体性、有效性），并给出A-F等级
- ✅ **标注模板管理** - 支持创建和管理标注模板，快速填充常见设备类型的标注结构
- ✅ **标注版本控制** - 完整的版本历史跟踪，支持查看版本列表、恢复历史版本
- ✅ **多模型对比生成** - 使用多个AI模型对比生成，自动选择最佳质量结果
- ✅ **Excel双向导入** - 支持从Excel文件导入标注数据（反向导入）
- ✅ **JSON批量导入** - 支持从外部JSON文件批量导入标注数据

### 使用方法

#### 1. 基本使用 - 生成所有标注

```bash
# 设置API密钥
export OPENAI_API_KEY=your_api_key_here

# 生成所有案例的标注
python tools/generate_ground_truth.py
```

#### 2. 增量模式 - 只生成新案例

```bash
# 只处理没有标注文件的案例
python tools/generate_ground_truth.py --incremental
```

#### 3. 交互式审核模式

```bash
# 启动交互式审核界面
python tools/generate_ground_truth.py --review
```

审核操作说明：
- `a` 或 `y` - 通过审核，标记为已审核
- `r` - 重新生成当前标注
- `e` - 编辑当前标注（支持编辑故障类型、严重程度、诊断推理）
- `s` - 跳过当前标注
- `q` - 退出审核模式

#### 4. 导出为Excel

```bash
# 导出所有标注为Excel格式
python tools/generate_ground_truth.py --export

# 指定输出路径
python tools/generate_ground_truth.py --export --excel-path custom/path.xlsx
```

Excel文件包含3个工作表：
- **真值标注** - 所有标注的详细数据
- **统计** - 总体统计信息（总数、已审核数、未审核数）
- **设备统计** - 按设备类型分组的统计

#### 5. 批量修改

```bash
# 批量修改所有标注
# 示例：统一修改严重程度为"中"
python tools/generate_ground_truth.py --batch-modify "严重程度=中"
```

### 工作流程

```
┌─────────────────────────────────────────────────────────────┐
│                    真值标注生成流程                          │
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
│            ↓                                               │
│  7. 解析AI返回的JSON结果                                    │
│            ↓                                               │
│  8. 保存到 workspace/data/ground_truth/                     │
│            ↓                                               │
│  9. [可选] 交互式审核                                       │
│     - 通过审核 / 重新生成 / 编辑 / 跳过                       │
│            ↓                                               │
│  10. [可选] 导出为Excel                                     │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 命令行参数

#### 基础参数（v2.0）

| 参数 | 简写 | 说明 |
|------|------|------|
| `--incremental` | `-i` | 增量模式：只生成新案例 |
| `--review` | `-r` | 交互式审核模式 |
| `--export` | `-e` | 导出为Excel格式 |
| `--batch-modify` | `-m` | 批量修改模式 |
| `--images-dir` | - | 图片目录路径（默认: workspace/images） |
| `--output-dir` | - | 输出目录路径（默认: workspace/data/ground_truth） |
| `--excel-path` | - | Excel导出路径（默认: workspace/output/ground_truth_export.xlsx） |

#### v3.0 新增参数

| 参数 | 说明 |
|------|------|
| `--multi-model` | 多模型对比生成模式（使用多个AI模型生成，选择最佳结果） |
| `--enable-versioning` | 启用版本控制（自动保存每次修改的版本） |
| `--list-templates` | 列出所有可用的标注模板 |
| `--apply-template CASE_ID TEMPLATE` | 应用指定模板到指定案例 |
| `--import-excel PATH` | 从Excel文件导入标注数据 |
| `--import-json PATH` | 从JSON文件批量导入标注数据 |
| `--versions CASE_ID` | 查看指定案例的版本历史 |
| `--restore CASE_ID VERSION` | 恢复指定案例到指定版本 |

### 输出格式

#### 基础格式（v2.0）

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
  "reviewed": false,
  "reviewer": null,
  "reviewed_at": null
}
```

#### v3.0 新增字段

```json
{
  // ... 基础字段 ...

  // 质量评分（v3.0新增）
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

  // 版本控制（v3.0新增）
  "version": 2,
  "previous_version": 1,
  "version_history": [
    {
      "version": 1,
      "modified_at": "2025-01-09T10:00:00",
      "modified_by": "system",
      "change_summary": "初始生成"
    },
    {
      "version": 2,
      "modified_at": "2025-01-10T15:30:00",
      "modified_by": "user",
      "change_summary": "修正了严重程度"
    }
  ]
}
```

### v3.0 功能使用示例

#### 1. 质量评分

所有生成的标注都会自动进行质量评分：

```bash
# 生成标注（自动评分）
python tools/generate_ground_truth.py

# 导出时会包含质量评分
python tools/generate_ground_truth.py --export
```

质量评分等级：
- **A级** (90-100分): 优秀
- **B级** (80-89分): 良好
- **C级** (70-79分): 中等
- **D级** (60-69分): 及格
- **F级** (<60分): 不及格

#### 2. 模板管理

```bash
# 列出所有可用模板
python tools/generate_ground_truth.py --list-templates

# 应用模板到指定案例
python tools/generate_ground_truth.py --apply-template "案例1-汽轮机-汽封摩擦" "汽轮机-通用"
```

内置模板：
- `汽轮机-通用`: 汽轮机设备通用模板
- `压缩机-通用`: 压缩机设备通用模板

#### 3. 版本控制

```bash
# 启用版本控制生成标注
python tools/generate_ground_truth.py --enable-versioning

# 查看指定案例的版本历史
python tools/generate_ground_truth.py --versions "案例1-汽轮机-汽封摩擦"

# 恢复到指定版本
python tools/generate_ground_truth.py --restore "案例1-汽轮机-汽封摩擦" 1
```

#### 4. 多模型对比生成

```bash
# 使用多个AI模型对比生成（自动选择最佳结果）
python tools/generate_ground_truth.py --multi-model
```

默认使用的模型：`gpt-4o`, `claude-3-5-sonnet-20241022`, `gemini-2.5-pro`

#### 5. Excel双向导入

```bash
# 从Excel导入标注
python tools/generate_ground_truth.py --import-excel ~/Desktop/labels.xlsx

# 导出到Excel（包含质量评分）
python tools/generate_ground_truth.py --export
```

#### 6. JSON批量导入

```bash
# 从JSON文件导入（支持多种格式）
python tools/generate_ground_truth.py --import-json ~/external_labels.json
```

支持的JSON格式：
- 单个标注对象
- 标注数组
- 包含 `annotations` 键的对象

### 审核状态字段

- `reviewed` - 是否已审核 (true/false)
- `reviewer` - 审核者标识
- `reviewed_at` - 审核时间 (ISO 8601格式)

### 配置选项

工具会从 `evaluate.py` 读取以下配置：
- `api_base_url`: API基础URL
- `models`: 使用的模型列表（取第一个）
- `api_key`: API密钥（也可通过环境变量设置）

### 依赖安装

```bash
# 基础依赖（必需）
pip install openai

# Excel导出功能（可选）
pip install pandas openpyxl
```

### 使用示例

#### 完整工作流程示例

```bash
# 步骤1: 生成所有标注
python tools/generate_ground_truth.py

# 步骤2: 交互式审核
python tools/generate_ground_truth.py --review

# 步骤3: 导出为Excel查看
python tools/generate_ground_truth.py --export

# 步骤4: 后续添加新案例时，使用增量模式
python tools/generate_ground_truth.py --incremental
```

#### 高级用法

```bash
# 只审核特定目录的标注
python tools/generate_ground_truth.py --review --output-dir custom/path

# 导出到自定义位置
python tools/generate_ground_truth.py --export --excel-path ~/Desktop/labels.xlsx

# 批量修改所有标注的严重程度
python tools/generate_ground_truth.py --batch-modify "严重程度=中"
```

### 注意事项

1. **API成本**: 每个案例需要一次API调用，请注意使用成本
2. **人工审核**: 生成的内容需要人工审核和修改，确保准确性
3. **知识库质量**: 生成质量取决于知识库的完整性和准确性
4. **图片质量**: 图片清晰度会影响AI分析效果
5. **Excel功能**: 需要安装 pandas 和 openpyxl 库

### 故障排查

**问题**: 提示"未找到图片文件"
- **解决**: 确保 `workspace/images/` 下有案例目录，且目录中有图片文件

**问题**: API调用失败
- **解决**: 检查API密钥是否正确，网络连接是否正常

**问题**: AI返回的不是有效的JSON格式
- **解决**: 可能是API响应异常，可以手动重试或检查提示词

**问题**: Excel导出失败
- **解决**: 安装依赖 `pip install pandas openpyxl`

**问题**: 增量模式没有生成新案例
- **解决**: 检查 `workspace/images/` 下是否有新的案例目录（没有对应标注文件的）

### 功能对比

| 功能 | v1.0 | v2.0 | v3.0 |
|------|:----:|:----:|:----:|
| 自动生成标注 | ✅ | ✅ | ✅ |
| 增量更新 | ❌ | ✅ | ✅ |
| 批量修改 | ❌ | ✅ | ✅ |
| 交互式审核 | ❌ | ✅ | ✅ |
| Excel导出 | ❌ | ✅ | ✅ |
| Excel导入 | ❌ | ❌ | ✅ |
| JSON导入 | ❌ | ❌ | ✅ |
| 命令行参数 | ❌ | ✅ | ✅ |
| 审核状态跟踪 | ❌ | ✅ | ✅ |
| 质量自动评分 | ❌ | ❌ | ✅ |
| 标注模板 | ❌ | ❌ | ✅ |
| 版本控制 | ❌ | ❌ | ✅ |
| 多模型对比 | ❌ | ❌ | ✅ |

### 未来扩展方向

#### 已完成（v3.0）
- ✅ 支持从Excel导入标注（反向导入）
- ✅ 支持多模型对比生成（选择最佳结果）
- ✅ 添加标注模板功能
- ✅ 支持批量导入外部标注数据（Excel + JSON）
- ✅ 添加标注质量自动评分
- ✅ 支持标注版本控制

#### 计划中（未来版本）
- [ ] 添加Web界面审核（替代CLI）- 需要额外Web框架支持
