# EMR Writing Sentry - 电子病历书写时实时缺陷标注系统

## 项目简介

EMR Writing Sentry（电子病历书写时实时缺陷标注系统）将质控规则逆向建模为「书写时实时提示规则」，在医生书写病历时对必填项、互斥项、时间序矛盾进行即时标注，减少病历返修，提升质控效率。

## 核心功能

- **必填项检测**：自动检查主诉、现病史、体格检查、诊断、处置等必填字段是否完整
- **互斥项检测**：检测入院记录与出院记录不能同时为空等互斥规则
- **时间序检测**：检查入院时间 < 手术时间 < 出院时间等时间逻辑顺序
- **完整性评分**：综合三个维度计算病历完整性得分（0-100）
- **HTML 报告生成**：可视化展示违规详情和整改建议
- **LLM 整改建议**（Mock 模式）：根据违规项生成中文整改建议

## 架构图

```mermaid
flowchart LR
    subgraph Python核心引擎
        A[RuleParser<br/>规则解析器] --> B[RuleEngine<br/>规则编排引擎]
        B --> C[RequiredFieldDetector<br/>必填项检测器]
        B --> D[MutualExclusionDetector<br/>互斥项检测器]
        B --> E[TemporalSequenceDetector<br/>时间序检测器]
        C --> F[CompletenessScorer<br/>完整性评分器]
        D --> F
        E --> F
        F --> G[ReportGenerator<br/>HTML报告生成器]
        F --> H[LLMSuggester<br/>LLM整改建议]
    end

    subgraph CLI入口
        I[Python CLI] --> A
        J[Node.js CLI] --> I
    end

    K[病历YAML] --> A
    G --> L[HTML报告]
    H --> M[整改建议]
```

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **核心引擎** | Python 3.10+ | 质控规则解析、病历分析、报告生成 |
| **规则定义** | YAML + Pydantic | 结构化质控规则，运行时 schema 校验 |
| **报告渲染** | Jinja2 | HTML 报告模板引擎 |
| **CLI 入口** | TypeScript + Node.js | 跨平台命令行工具 |
| **类型桥接** | child_process + spawn | Node.js 调用 Python 引擎的进程间通信 |
| **配置管理** | dotenv | 环境变量配置（PYTHON_PATH、REPORT_DIR 等） |
| **日志** | chalk | 彩色格式化日志输出 |
| **测试** | pytest + Jest | Python/Node.js 双测试套件 |

## 快速开始

### Python 环境

```bash
# 安装依赖
pip install -r requirements.txt

# 分析病历
python -m src.cli analyze data/sample_mr_complex.yaml

# 生成 HTML 报告
python -m src.cli report data/sample_mr_complex.yaml --output report.html
```

### Node.js CLI

```bash
# 安装依赖
npm install

# 构建
npm run build

# 分析病历
npm start -- analyze data/sample_mr_complex.yaml

# 生成报告
npm start -- report data/sample_mr_complex.yaml
```

## 示例输出

### analyze 命令

```bash
$ python -m src.cli analyze data/sample_mr_complex.yaml
```

**输出示例（完整病历，无违规）：**

```json
{
  "patient_id": "sample_complete",
  "violation_count": 0,
  "score": 100.0,
  "missing_fields": [],
  "exclusion_violations": [],
  "temporal_violations": [],
  "suggestions": []
}
```

**输出示例（复合违规病历）：**

```json
{
  "patient_id": "sample_complex",
  "violation_count": 17,
  "score": 11.54,
  "missing_fields": [
    {"field": "手术记录", "severity": "high"},
    {"field": "出院记录", "severity": "high"},
    {"field": "病程记录", "severity": "medium"}
  ],
  "exclusion_violations": [
    {"rule": "入院记录与出院记录不能同时为空", "fields": ["入院记录", "出院记录"]}
  ],
  "temporal_violations": [
    {"field": "手术时间", "message": "手术时间早于入院时间", "severity": "high"},
    {"field": "出院时间", "message": "出院时间早于手术时间", "severity": "high"}
  ]
}
```

### report 命令

```bash
$ python -m src.cli report data/sample_mr_complex.yaml --output report.html
```

**输出：** 生成了包含评分仪表盘、缺失项表格、时间线 ASCII 图的 HTML 报告（`report.html`）。

### Node.js CLI

```bash
$ npx ts-node src/index.ts analyze data/sample_mr_complex.yaml
# 输出同上 JSON 格式

$ npx ts-node src/index.ts report data/sample_mr_complex.yaml
# 输出：Report generated: report.html
```

## 目录结构

```
emr-writing-sentry/
├── src/                    # Python 源代码
│   ├── rule_parser.py      # 质控规则解析器
│   ├── models.py           # 数据结构定义
│   ├── required_field_detector.py   # 必填项检测器
│   ├── mutual_exclusion_detector.py  # 互斥项检测器
│   ├── temporal_sequence_detector.py # 时间序检测器
│   ├── completeness_scorer.py        # 完整性评分器
│   ├── rule_engine.py      # 规则编排引擎
│   ├── report_generator.py # HTML 报告生成器
│   ├── llm_suggester.py    # LLM 整改建议生成器
│   └── cli.py              # CLI 入口
├── rules/                  # 质控规则定义
│   ├── clinical_note_rules.yaml
│   └── schema.py
├── data/                   # 测试病历数据
│   └── sample_*.yaml
├── templates/              # Jinja2 报告模板
├── tests/                  # 测试代码
└── README.md
```

## 测试

```bash
# Python 测试
pytest tests/ -v

# Node.js 测试
npm test
```

## 许可

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
