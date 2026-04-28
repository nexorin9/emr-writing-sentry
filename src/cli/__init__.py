"""CLI 入口：命令行工具用于病历质控分析"""
import argparse
import json
import sys
from pathlib import Path

from src.rule_engine import RuleEngine
from src.report_generator import ReportGenerator


DEFAULT_RULES_PATH = Path(__file__).parent.parent / "rules" / "clinical_note_rules.yaml"


def load_mr_data(file_path: str) -> dict:
    """加载病历 YAML 文件"""
    import yaml
    with open(file_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def cmd_analyze(args):
    """执行病历分析命令"""
    mr_file = Path(args.mr_file)
    rules_file = Path(args.rules) if args.rules else DEFAULT_RULES_PATH

    if not mr_file.exists():
        print(f"错误：病历文件不存在: {mr_file}", file=sys.stderr)
        return 1

    if not rules_file.exists():
        print(f"错误：规则文件不存在: {rules_file}", file=sys.stderr)
        return 1

    # 加载病历数据
    mr_data = load_mr_data(str(mr_file))

    # 创建规则引擎
    engine = RuleEngine.from_yaml(str(rules_file))

    # 执行分析
    result = engine.analyze(mr_data)

    # 输出结果
    if args.output == "json":
        output = {
            "patient_id": result.patient_id,
            "violation_count": result.violation_count,
            "score": result.score_result.total_score,
            "missing_fields": [
                {
                    "field_name": f.field_name,
                    "display_name": f.display_name,
                    "description": f.description,
                    "severity": f.severity
                }
                for f in result.missing_fields
            ],
            "exclusion_violations": [
                {
                    "rule_id": v.rule_id,
                    "rule_name": v.rule_name,
                    "fields": v.fields,
                    "message": v.message,
                    "severity": v.severity
                }
                for v in result.exclusion_violations
            ],
            "temporal_violations": [
                {
                    "rule_id": v.rule_id,
                    "rule_name": v.rule_name,
                    "field_name": v.field_name,
                    "field_display": v.field_display,
                    "message": v.message,
                    "severity": v.severity
                }
                for v in result.temporal_violations
            ]
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        # 友好文本输出
        print(f"\n{'='*50}")
        print(f"患者ID: {result.patient_id}")
        print(f"综合得分: {result.score_result.total_score:.1f}/100")
        print(f"{'='*50}")

        if result.missing_fields:
            print(f"\n[缺失必填项] {len(result.missing_fields)} 项:")
            for f in result.missing_fields:
                print(f"  - {f.display_name}: {f.description}")

        if result.exclusion_violations:
            print(f"\n[互斥项违规] {len(result.exclusion_violations)} 项:")
            for v in result.exclusion_violations:
                print(f"  - {v.rule_name}: {v.message}")

        if result.temporal_violations:
            print(f"\n[时间序问题] {len(result.temporal_violations)} 项:")
            for v in result.temporal_violations:
                print(f"  - {v.field_display}: {v.message}")

        if not result.missing_fields and not result.exclusion_violations and not result.temporal_violations:
            print("\n[OK] 所有检查项均通过")

    return 0


def cmd_report(args):
    """生成 HTML 报告命令"""
    mr_file = Path(args.mr_file)
    rules_file = Path(args.rules) if args.rules else DEFAULT_RULES_PATH
    output_file = Path(args.output) if args.output else mr_file.with_suffix('.report.html')

    if not mr_file.exists():
        print(f"错误：病历文件不存在: {mr_file}", file=sys.stderr)
        return 1

    if not rules_file.exists():
        print(f"错误：规则文件不存在: {rules_file}", file=sys.stderr)
        return 1

    # 加载病历数据
    mr_data = load_mr_data(str(mr_file))

    # 创建规则引擎
    engine = RuleEngine.from_yaml(str(rules_file))

    # 执行分析
    result = engine.analyze(mr_data)

    # 生成报告（使用 ReportGenerator 默认的 templates 路径）
    generator = ReportGenerator()
    output_path = generator.generate(result, str(output_file))

    print(f"报告已生成: {output_path}")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="emr-writing-sentry: 电子病历书写时实时缺陷标注系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s analyze data/sample_mr_complex.yaml
  %(prog)s analyze data/sample_mr_complex.yaml --rules rules/clinical_note_rules.yaml --output json
  %(prog)s report data/sample_mr_complex.yaml
  %(prog)s report data/sample_mr_complex.yaml --output report.html
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # analyze 子命令
    analyze_parser = subparsers.add_parser("analyze", help="分析病历文件")
    analyze_parser.add_argument("mr_file", help="病历 YAML 文件路径")
    analyze_parser.add_argument("--rules", "-r", help="规则 YAML 文件路径（可选）")
    analyze_parser.add_argument(
        "--output", "-o",
        choices=["text", "json"],
        default="text",
        help="输出格式（默认: text）"
    )

    # report 子命令
    report_parser = subparsers.add_parser("report", help="生成 HTML 报告")
    report_parser.add_argument("mr_file", help="病历 YAML 文件路径")
    report_parser.add_argument("--rules", "-r", help="规则 YAML 文件路径（可选）")
    report_parser.add_argument("--output", "-o", help="输出 HTML 文件路径（可选）")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "analyze":
        return cmd_analyze(args)
    elif args.command == "report":
        return cmd_report(args)

    return 0


if __name__ == "__main__":
    sys.exit(main())