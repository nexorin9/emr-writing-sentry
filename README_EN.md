# EMR Writing Sentry - Real-Time Defect Annotation System for EMR Writing

## Project Overview

EMR Writing Sentry (电子病历书写时实时缺陷标注系统) reverse-engineers quality control rules into "real-time writing hints," providing instant annotations for required fields, mutually exclusive fields, and temporal contradictions as doctors write medical records, reducing revision cycles and improving quality control efficiency.

## Core Features

- **Required Field Detection**: Automatically checks completeness of required fields such as chief complaint, present illness history, physical examination, diagnosis, and treatment
- **Mutual Exclusion Detection**: Detects mutual exclusion rules such as "admission record and discharge record cannot both be empty"
- **Temporal Sequence Detection**: Validates time logic ordering such as admission time < surgery time < discharge time
- **Completeness Scoring**: Calculates record completeness score (0-100) across three dimensions
- **HTML Report Generation**: Visualizes violation details and remediation suggestions
- **LLM Remediation Suggestions** (Mock Mode): Generates Chinese remediation suggestions based on violations

## Architecture

```mermaid
flowchart LR
    subgraph Python Core Engine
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

    subgraph CLI Entry
        I[Python CLI] --> A
        J[Node.js CLI] --> I
    end

    K[Medical Record YAML] --> A
    G --> L[HTML Report]
    H --> M[Remediation Suggestions]
```

## Tech Stack

| Layer | Technology | Description |
|------|------|------|
| **Core Engine** | Python 3.10+ | Quality control rule parsing, record analysis, report generation |
| **Rule Definition** | YAML + Pydantic | Structured QC rules with runtime schema validation |
| **Report Rendering** | Jinja2 | HTML report template engine |
| **CLI Entry** | TypeScript + Node.js | Cross-platform command-line tool |
| **Type Bridge** | child_process + spawn | Inter-process communication between Node.js and Python engine |
| **Config Management** | dotenv | Environment variable configuration (PYTHON_PATH, REPORT_DIR, etc.) |
| **Logging** | chalk | Colored formatted log output |
| **Testing** | pytest + Jest | Python/Node.js dual test suites |

## Quick Start

### Python Environment

```bash
# Install dependencies
pip install -r requirements.txt

# Analyze medical records
python -m src.cli analyze data/sample_mr_complex.yaml

# Generate HTML report
python -m src.cli report data/sample_mr_complex.yaml --output report.html
```

### Node.js CLI

```bash
# Install dependencies
npm install

# Build
npm run build

# Analyze medical records
npm start -- analyze data/sample_mr_complex.yaml

# Generate report
npm start -- report data/sample_mr_complex.yaml
```

## Example Output

### analyze Command

```bash
$ python -m src.cli analyze data/sample_mr_complex.yaml
```

**Output (complete record, no violations):**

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

**Output (record with multiple violations):**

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

### report Command

```bash
$ python -m src.cli report data/sample_mr_complex.yaml --output report.html
```

**Output:** Generates an HTML report containing a score dashboard, missing fields table, and timeline ASCII chart (`report.html`).

### Node.js CLI

```bash
$ npx ts-node src/index.ts analyze data/sample_mr_complex.yaml
# Same JSON output as above

$ npx ts-node src/index.ts report data/sample_mr_complex.yaml
# Output: Report generated: report.html
```

## Directory Structure

```
emr-writing-sentry/
├── src/                    # Python source code
│   ├── rule_parser.py      # QC rule parser
│   ├── models.py           # Data structure definitions
│   ├── required_field_detector.py   # Required field detector
│   ├── mutual_exclusion_detector.py  # Mutual exclusion detector
│   ├── temporal_sequence_detector.py # Temporal sequence detector
│   ├── completeness_scorer.py        # Completeness scorer
│   ├── rule_engine.py      # Rule orchestration engine
│   ├── report_generator.py # HTML report generator
│   ├── llm_suggester.py    # LLM remediation suggestion generator
│   └── cli.py              # CLI entry point
├── rules/                  # QC rule definitions
│   ├── clinical_note_rules.yaml
│   └── schema.py
├── data/                   # Test medical record data
│   └── sample_*.yaml
├── templates/              # Jinja2 report templates
├── tests/                  # Test code
└── README.md
```

## Testing

```bash
# Python tests
pytest tests/ -v

# Node.js tests
npm test
```

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
