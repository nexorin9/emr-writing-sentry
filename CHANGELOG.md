# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-04-28

### Added

- **质控规则引擎**
  - 必填项检测器（RequiredFieldDetector）：检测主诉、现病史、体格检查、诊断、处置等必填字段
  - 互斥项检测器（MutualExclusionDetector）：检测入院记录与出院记录不能同时为空等互斥规则
  - 时间序检测器（TemporalSequenceDetector）：检查入院时间 < 手术时间 < 出院时间等时间逻辑顺序
  - 完整性评分器（CompletenessScorer）：综合三个维度计算病历完整性得分（0-100）

- **规则定义**
  - YAML 格式质控规则（clinical_note_rules.yaml）
  - Pydantic 数据模型（schema.py）

- **报告生成**
  - HTML 报告生成器（ReportGenerator）：可视化展示违规详情和整改建议
  - Jinja2 报告模板：评分仪表盘、缺失项表格、时间线 ASCII 图

- **LLM 整改建议**
  - MockLLMSuggester：基于模板的整改建议生成
  - OpenAILLMSuggester：可选 OpenAI 集成框架

- **CLI 工具**
  - Python CLI：analyze / report 子命令
  - Node.js CLI：TypeScript/Node.js 实现，调用 Python 引擎
  - 配置文件管理（dotenv）、彩色日志输出

- **测试**
  - Python 单元测试（pytest）：覆盖所有检测器和规则引擎
  - Node.js 单元测试（Jest + ts-jest）
  - 端到端集成测试
  - 批量性能测试（100份病历 < 100秒）

### Technical Stack

- Python 3.10+（核心引擎）
- TypeScript + Node.js（CLI 入口）
- YAML + Pydantic（规则定义）
- Jinja2（报告渲染）
- pytest + Jest（测试）
