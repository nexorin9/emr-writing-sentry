"""测试 HTML 报告生成器"""
import os
import tempfile
import pytest
from pathlib import Path

from src.report_generator import ReportGenerator
from src.rule_engine import RuleEngine
from src.models import MissingField, ExclusionViolation, TemporalViolation, ScoreResult, AnalysisResult


@pytest.fixture
def report_generator():
    """创建报告生成器实例"""
    return ReportGenerator()


@pytest.fixture
def sample_analysis_result():
    """创建示例分析结果（无违规）"""
    score = ScoreResult(
        total_score=100.0,
        required_fields_score=100.0,
        mutual_exclusion_score=100.0,
        temporal_sequence_score=100.0,
        missing_fields_count=0,
        exclusion_violations_count=0,
        temporal_violations_count=0,
        max_missing_fields=10,
        max_exclusion_violations=2,
        max_temporal_violations=5
    )
    return AnalysisResult(
        patient_id="TEST001",
        score_result=score,
        missing_fields=[],
        exclusion_violations=[],
        temporal_violations=[]
    )


@pytest.fixture
def sample_analysis_result_with_violations():
    """创建示例分析结果（有违规）"""
    score = ScoreResult(
        total_score=45.67,
        required_fields_score=50.0,
        mutual_exclusion_score=50.0,
        temporal_sequence_score=36.67,
        missing_fields_count=3,
        exclusion_violations_count=1,
        temporal_violations_count=2,
        max_missing_fields=10,
        max_exclusion_violations=2,
        max_temporal_violations=5
    )
    missing_fields = [
        MissingField(
            field_name="chief_complaint",
            display_name="主诉",
            description="患者主要症状或体征",
            severity="error",
            group_name="门诊记录"
        ),
        MissingField(
            field_name="present_illness",
            display_name="现病史",
            description="当前疾病的发生、发展经过",
            severity="error",
            group_name="门诊记录"
        ),
        MissingField(
            field_name="physical_exam",
            display_name="体格检查",
            description="体格检查结果",
            severity="warning",
            group_name="门诊记录"
        )
    ]
    exclusion_violations = [
        ExclusionViolation(
            rule_id="EX001",
            rule_name="入院出院记录互斥",
            fields=["admission_record", "discharge_record"],
            severity="error",
            message="入院记录和出院记录不能同时为空"
        )
    ]
    temporal_violations = [
        TemporalViolation(
            rule_id="TS001",
            rule_name="入院手术时间序",
            field_name="surgery_time",
            field_display="手术时间",
            severity="error",
            message="手术时间（2026-04-20 08:00）早于入院时间（2026-04-20 10:00）",
            earlier_value="2026-04-20 08:00",
            later_value="2026-04-20 10:00"
        ),
        TemporalViolation(
            rule_id="TS002",
            rule_name="体温记录时间",
            field_name="temperature_time",
            field_display="体温记录时间",
            severity="warning",
            message="体温记录时间晚于当前时间",
            earlier_value=None,
            later_value="2026-04-28 15:00"
        )
    ]
    return AnalysisResult(
        patient_id="TEST002",
        score_result=score,
        missing_fields=missing_fields,
        exclusion_violations=exclusion_violations,
        temporal_violations=temporal_violations
    )


def test_generate_report_no_violations(report_generator, sample_analysis_result, tmp_path):
    """测试生成无违规病历的报告"""
    output_file = tmp_path / "report_no_violations.html"
    result = report_generator.generate(sample_analysis_result, str(output_file))

    assert result == str(output_file)
    assert output_file.exists()

    content = output_file.read_text(encoding='utf-8')
    assert "TEST001" in content
    assert "100" in content  # score
    assert "OK" in content  # no violations message
    assert "violation-card" in content


def test_generate_report_with_violations(report_generator, sample_analysis_result_with_violations, tmp_path):
    """测试生成有违规病历的报告"""
    output_file = tmp_path / "report_with_violations.html"
    result = report_generator.generate(sample_analysis_result_with_violations, str(output_file))

    assert result == str(output_file)
    assert output_file.exists()

    content = output_file.read_text(encoding='utf-8')
    assert "TEST002" in content
    assert "45" in content  # score (format: 45.7)
    assert "missing" in content.lower() or "缺失" in content
    assert "主诉" in content
    assert "互斥" in content


def test_generate_report_creates_parent_dirs(report_generator, sample_analysis_result, tmp_path):
    """测试生成报告时自动创建父目录"""
    output_file = tmp_path / "subdir" / "report.html"
    result = report_generator.generate(sample_analysis_result, str(output_file))

    assert result == str(output_file)
    assert output_file.exists()


def test_generate_report_with_real_data(report_generator):
    """测试使用真实病历数据生成报告"""
    engine = RuleEngine.from_yaml('rules/clinical_note_rules.yaml')
    import yaml

    with open('data/sample_mr_complete.yaml', 'r', encoding='utf-8') as f:
        mr_data = yaml.safe_load(f)

    result = engine.analyze(mr_data)
    with tempfile.NamedTemporaryFile(suffix='.html', delete=False, mode='w', encoding='utf-8') as f:
        output_path = f.name

    try:
        report_path = report_generator.generate(result, output_path)
        assert Path(report_path).exists()
        content = Path(report_path).read_text(encoding='utf-8')
        assert len(content) > 5000  # should be substantial
        assert "电子病历质控分析报告" in content
    finally:
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_prepare_template_data(report_generator, sample_analysis_result_with_violations):
    """测试模板数据准备"""
    data = report_generator._prepare_template_data(sample_analysis_result_with_violations)

    assert data["patient_id"] == "TEST002"
    assert data["score"].total_score == 45.67
    assert len(data["missing_fields"]) == 3
    assert len(data["exclusion_violations"]) == 1
    assert len(data["temporal_violations"]) == 2
    assert len(data["suggestions"]) == 6  # 3 missing + 1 exclusion + 2 temporal


def test_generate_timeline_events(report_generator, sample_analysis_result_with_violations):
    """测试时间线事件生成"""
    events = report_generator._generate_timeline_events(sample_analysis_result_with_violations)

    assert len(events) > 0
    assert any("ERROR" in e for e in events)
    assert any("45" in e for e in events)


def test_generate_suggestions(report_generator, sample_analysis_result_with_violations):
    """测试整改建议生成"""
    suggestions = report_generator._generate_suggestions(sample_analysis_result_with_violations)

    assert len(suggestions) == 6
    assert all("field" in s and "advice" in s for s in suggestions)

    # Check that suggestions are in Chinese
    for s in suggestions:
        assert len(s["field"]) > 0
        assert len(s["advice"]) > 0
