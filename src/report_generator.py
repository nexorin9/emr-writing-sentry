"""HTML 报告生成器：将分析结果渲染为可读的 HTML 报告"""
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape, TemplateNotFound

from src.models import AnalysisResult, ScoreResult, MissingField, ExclusionViolation, TemporalViolation


class ReportGenerator:
    """HTML 报告生成器"""

    def __init__(self, template_dir: Optional[str] = None):
        """
        初始化报告生成器

        Args:
            template_dir: 模板目录路径，默认为当前目录下的 templates/
        """
        if template_dir is None:
            template_dir = Path(__file__).parent.parent / "templates"
        else:
            template_dir = Path(template_dir)

        self.template_dir = template_dir
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def generate(self, analysis_result: AnalysisResult, output_path: str) -> str:
        """
        生成 HTML 报告

        Args:
            analysis_result: 分析结果
            output_path: 输出文件路径

        Returns:
            生成的报告文件路径
        """
        # 准备模板数据
        template_data = self._prepare_template_data(analysis_result)

        # 渲染模板
        template = self.env.get_template("report_template.html")
        html_content = template.render(**template_data)

        # 写入文件
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html_content, encoding='utf-8')

        return str(output_path)

    def generate_from_dict(self, analysis_dict: Dict[str, Any], output_path: str) -> str:
        """
        从字典数据生成报告（用于 CLI 桥接层）

        Args:
            analysis_dict: 分析结果字典
            output_path: 输出文件路径

        Returns:
            生成的报告文件路径
        """
        # 重建 AnalysisResult
        score_dict = analysis_result_dict.get("score_result", {})
        score_result = ScoreResult(
            total_score=score_dict.get("total_score", 0),
            required_fields_score=score_dict.get("required_fields_score", 0),
            mutual_exclusion_score=score_dict.get("mutual_exclusion_score", 0),
            temporal_sequence_score=score_dict.get("temporal_sequence_score", 0),
            missing_fields_count=score_dict.get("missing_fields_count", 0),
            exclusion_violations_count=score_dict.get("exclusion_violations_count", 0),
            temporal_violations_count=score_dict.get("temporal_violations_count", 0),
            max_missing_fields=score_dict.get("max_missing_fields", 0),
            max_exclusion_violations=score_dict.get("max_exclusion_violations", 0),
            max_temporal_violations=score_dict.get("max_temporal_violations", 0),
        )

        missing_fields = [
            MissingField(
                field_name=f.get("field_name", ""),
                display_name=f.get("display_name", ""),
                description=f.get("description", ""),
                severity=f.get("severity", "warning"),
                group_name=f.get("group_name", "")
            )
            for f in analysis_dict.get("missing_fields", [])
        ]

        exclusion_violations = [
            ExclusionViolation(
                rule_id=v.get("rule_id", ""),
                rule_name=v.get("rule_name", ""),
                fields=v.get("fields", []),
                severity=v.get("severity", "warning"),
                message=v.get("message", "")
            )
            for v in analysis_dict.get("exclusion_violations", [])
        ]

        temporal_violations = [
            TemporalViolation(
                rule_id=v.get("rule_id", ""),
                rule_name=v.get("rule_name", ""),
                field_name=v.get("field_name", ""),
                field_display=v.get("field_display", ""),
                severity=v.get("severity", "warning"),
                message=v.get("message", ""),
                earlier_value=v.get("earlier_value"),
                later_value=v.get("later_value")
            )
            for v in analysis_dict.get("temporal_violations", [])
        ]

        analysis_result_obj = AnalysisResult(
            patient_id=analysis_dict.get("patient_id", "unknown"),
            score_result=score_result,
            missing_fields=missing_fields,
            exclusion_violations=exclusion_violations,
            temporal_violations=temporal_violations
        )

        return self.generate(analysis_result_obj, output_path)

    def _prepare_template_data(self, result: AnalysisResult) -> Dict[str, Any]:
        """
        准备模板渲染所需的数据

        Args:
            result: 分析结果

        Returns:
            模板数据字典
        """
        # 生成时间线事件
        timeline_events = self._generate_timeline_events(result)

        # 生成整改建议
        suggestions = self._generate_suggestions(result)

        return {
            "patient_id": result.patient_id,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "score": result.score_result,
            "missing_fields": result.missing_fields,
            "exclusion_violations": result.exclusion_violations,
            "temporal_violations": result.temporal_violations,
            "timeline_events": timeline_events,
            "suggestions": suggestions
        }

    def _generate_timeline_events(self, result: AnalysisResult) -> List[str]:
        """
        生成时间线 ASCII 图事件

        Args:
            result: 分析结果

        Returns:
            时间线事件列表
        """
        events = []

        # 添加评分总结事件
        score = result.score_result.total_score
        if score >= 80:
            status = "ok"
            status_text = "[OK]"
        elif score >= 60:
            status = "warning"
            status_text = "[WARN]"
        else:
            status = "error"
            status_text = "[ERROR]"

        events.append(f"{status_text} 综合得分: {score:.1f}/100")

        # 添加缺失项事件
        if result.missing_fields:
            events.append(f"[ERROR] 缺失 {len(result.missing_fields)} 个必填项")
            for mf in result.missing_fields[:3]:  # 最多显示3个
                events.append(f"  - {mf.display_name}: {mf.description}")
            if len(result.missing_fields) > 3:
                events.append(f"  ... 还有 {len(result.missing_fields) - 3} 项")

        # 添加互斥项事件
        if result.exclusion_violations:
            events.append(f"[ERROR] {len(result.exclusion_violations)} 个互斥项违规")
            for ev in result.exclusion_violations[:2]:  # 最多显示2个
                events.append(f"  - {ev.rule_name}: {ev.message}")

        # 添加时间序事件
        if result.temporal_violations:
            events.append(f"[WARN] {len(result.temporal_violations)} 个时间序问题")
            for tv in result.temporal_violations[:2]:  # 最多显示2个
                events.append(f"  - {tv.field_display}: {tv.message}")

        if not result.missing_fields and not result.exclusion_violations and not result.temporal_violations:
            events.append("[OK] 所有检查项均通过")

        return events

    def _generate_suggestions(self, result: AnalysisResult) -> List[Dict[str, str]]:
        """
        生成整改建议

        Args:
            result: 分析结果

        Returns:
            建议列表，每项包含 field 和 advice
        """
        suggestions = []

        # 缺失必填项建议
        for mf in result.missing_fields:
            severity_text = "紧急" if mf.severity == "error" else "建议"
            suggestions.append({
                "field": f"{severity_text}补充: {mf.display_name}",
                "advice": f"请填写「{mf.display_name}」，说明：{mf.description}"
            })

        # 互斥项建议
        for ev in result.exclusion_violations:
            fields_str = "、".join(ev.fields)
            suggestions.append({
                "field": f"互斥关系修正: {ev.rule_name}",
                "advice": f"字段 [{fields_str}] 存在互斥关系，请检查并修正：{ev.message}"
            })

        # 时间序建议
        for tv in result.temporal_violations:
            suggestions.append({
                "field": f"时间序修正: {tv.field_display}",
                "advice": f"请修正时间顺序：{tv.message}"
            })

        return suggestions


# 用于 CLI 桥接层的模块级函数
def generate_report_from_json(json_path: str, output_path: str, template_dir: str = None) -> str:
    """
    从 JSON 文件生成报告

    Args:
        json_path: 分析结果 JSON 文件路径
        output_path: 输出 HTML 文件路径
        template_dir: 模板目录

    Returns:
        生成的报告文件路径
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    generator = ReportGenerator(template_dir)
    return generator.generate(data, output_path)
