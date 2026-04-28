# Contributing to EMR Writing Sentry

感谢您对 EMR Writing Sentry 项目的关注！欢迎提交 Pull Request 或 Issue。

## 开发环境

### Python 环境

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
.\venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt

# 运行测试
pytest tests/ -v

# 运行特定测试文件
pytest tests/test_rule_engine.py -v
```

### Node.js 环境

```bash
# 安装依赖
npm install

# 构建
npm run build

# 运行测试
npm test

# 清理构建产物
npm run clean
```

## 项目结构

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
├── data/                   # 测试病历数据
├── templates/              # Jinja2 报告模板
└── tests/                  # 测试代码
```

## 添加新规则

1. 编辑 `rules/clinical_note_rules.yaml`，添加新的必填项、互斥项或时间序规则
2. 运行测试确保现有功能不受影响：
   ```bash
   pytest tests/ -v
   ```
3. 验证新规则解析正确：
   ```bash
   python -m src.cli analyze data/sample_mr_complex.yaml
   ```

## 添加新检测器

1. 在 `src/` 目录下创建新的检测器类（如 `src/new_detector.py`）
2. 实现 `detect(mr_data, rules) -> List[Violation]` 方法
3. 在 `src/rule_engine.py` 中集成新检测器
4. 在 `tests/` 目录下添加对应的单元测试
5. 运行测试确保通过：
   ```bash
   pytest tests/test_new_detector.py -v
   ```

## 提交 PR

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature-name`
3. 提交更改：`git commit -m 'Add some feature'`
4. 推送到分支：`git push origin feature/your-feature-name`
5. 创建 Pull Request

## 报告问题

请在 [GitHub Issues](https://github.com/) 提交问题，包含：

- 问题描述
- 复现步骤
- 预期行为 vs 实际行为
- 环境信息（Python 版本、Node.js 版本等）

## 代码风格

- Python：遵循 PEP 8，使用 ruff 进行格式化
- TypeScript：遵循项目 tsconfig.json 的 strict 模式设置
