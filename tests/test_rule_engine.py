"""RuleEngine 端到端测试"""
import pytest
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rule_engine import RuleEngine


# 测试数据路径
RULES_PATH = Path(__file__).parent.parent / "rules" / "clinical_note_rules.yaml"


class TestRuleEngine:
    """规则引擎测试"""

    @pytest.fixture
    def engine(self):
        """创建规则引擎实例"""
        return RuleEngine.from_yaml(str(RULES_PATH))

    @pytest.fixture
    def complete_mr_data(self):
        """完整病历数据（无违规）"""
        return {
            "patient_id": "P001",
            "admission_time": "2024-01-15 10:00:00",
            "discharge_time": "2024-01-20 15:00:00",
            "chief_complaint": "腹痛3天",
            "present_illness": "患者3天前无明显诱因出现腹痛...",
            "physical_examination": "神志清，腹软，无压痛...",
            "diagnosis": "急性胃肠炎",
            "treatment_plan": "抗炎、补液、对症治疗",
            "admission_record": "入院记录内容...",
            "admitting_diagnosis": "急性腹痛",
            "discharge_record": "出院记录内容...",
            "discharge_diagnosis": "急性胃肠炎",
            "discharge_summary": "患者住院期间经过治疗...",
        }

    @pytest.fixture
    def missing_mr_data(self):
        """缺必填项病历"""
        return {
            "patient_id": "P002",
            "admission_time": "2024-01-15 10:00:00",
            "discharge_time": "2024-01-20 15:00:00",
            "chief_complaint": "",  # 缺失
            "present_illness": "患者3天前无明显诱因出现腹痛...",
            # 缺失 physical_examination
            "diagnosis": "急性胃肠炎",
            "treatment_plan": "抗炎、补液、对症治疗",
            "admission_record": "入院记录内容...",  # 填充以避免互斥违规
            "discharge_record": "",  # 填充以避免互斥违规
        }

    @pytest.fixture
    def exclusion_mr_data(self):
        """互斥违规病历"""
        return {
            "patient_id": "P003",
            "admission_time": "2024-01-15 10:00:00",
            "discharge_time": "2024-01-20 15:00:00",
            "chief_complaint": "腹痛3天",
            "present_illness": "患者3天前无明显诱因出现腹痛...",
            "physical_examination": "神志清，腹软，无压痛...",
            "diagnosis": "急性胃肠炎",
            "treatment_plan": "抗炎、补液、对症治疗",
            # 入院记录和出院记录都为空，违反 me001
            "admission_record": "",
            "discharge_record": "",
        }

    @pytest.fixture
    def temporal_mr_data(self):
        """时间序违规病历"""
        return {
            "patient_id": "P004",
            "admission_time": "2024-01-20 10:00:00",
            "discharge_time": "2024-01-15 15:00:00",  # 出院时间早于入院时间
            "chief_complaint": "腹痛3天",
            "present_illness": "患者3天前无明显诱因出现腹痛...",
            "physical_examination": "神志清，腹软，无压痛...",
            "diagnosis": "急性胃肠炎",
            "treatment_plan": "抗炎、补液、对症治疗",
        }

    @pytest.fixture
    def complex_mr_data(self):
        """多种违规复合病历"""
        return {
            "patient_id": "P005",
            "admission_time": "2024-01-20 10:00:00",
            "discharge_time": "2024-01-15 15:00:00",  # 时间序违规
            "chief_complaint": "",  # 缺失必填项
            "present_illness": "患者3天前无明显诱因出现腹痛...",
            "physical_examination": "神志清，腹软，无压痛...",
            "diagnosis": "急性胃肠炎",
            "treatment_plan": "抗炎、补液、对症治疗",
            "admission_record": "",  # 互斥违规（与出院记录同时为空）
            "discharge_record": "",
            "surgery_record": "手术记录内容",  # 手术记录存在
            # 但手术知情同意书为空，违反 me002
        }

    def test_engine_from_yaml(self, engine):
        """测试从 YAML 创建引擎"""
        assert engine is not None
        assert engine.required_field_detector is not None
        assert engine.mutual_exclusion_detector is not None
        assert engine.temporal_sequence_detector is not None
        assert engine.completeness_scorer is not None

    def test_analyze_complete_mr(self, engine, complete_mr_data):
        """测试完整病历分析（无违规）"""
        result = engine.analyze(complete_mr_data)

        assert result.patient_id == "P001"
        assert result.violation_count == 0
        assert len(result.missing_fields) == 0
        assert len(result.exclusion_violations) == 0
        assert len(result.temporal_violations) == 0
        assert result.score_result.total_score == 100.0

    def test_analyze_missing_mr(self, engine, missing_mr_data):
        """测试缺必填项病历"""
        result = engine.analyze(missing_mr_data)

        assert result.patient_id == "P002"
        assert result.violation_count > 0
        assert len(result.missing_fields) >= 2  # 至少缺主诉和体检
        assert result.score_result.total_score < 100.0

        # 验证缺失字段信息
        missing_names = [f.field_name for f in result.missing_fields]
        assert "chief_complaint" in missing_names
        assert "physical_examination" in missing_names

    def test_analyze_exclusion_mr(self, engine, exclusion_mr_data):
        """测试互斥违规病历"""
        result = engine.analyze(exclusion_mr_data)

        assert result.patient_id == "P003"
        assert result.violation_count > 0
        assert len(result.exclusion_violations) >= 1

        # 验证互斥违规信息
        violation = result.exclusion_violations[0]
        assert violation.rule_id == "me001"
        assert "admission_record" in violation.fields
        assert "discharge_record" in violation.fields

    def test_analyze_temporal_mr(self, engine, temporal_mr_data):
        """测试时间序违规病历"""
        result = engine.analyze(temporal_mr_data)

        assert result.patient_id == "P004"
        assert result.violation_count > 0
        assert len(result.temporal_violations) >= 1

        # 验证时间序违规信息
        violation = result.temporal_violations[0]
        assert violation.rule_id == "ts001"
        assert "discharge_time" in violation.field_name or "admission_time" in violation.field_name

    def test_analyze_complex_mr(self, engine, complex_mr_data):
        """测试复合违规病历"""
        result = engine.analyze(complex_mr_data)

        assert result.patient_id == "P005"
        # 应该有多种违规：时间序、必填项、互斥
        assert result.violation_count >= 3
        assert len(result.missing_fields) >= 1
        assert len(result.exclusion_violations) >= 2  # me001 和 me002
        assert len(result.temporal_violations) >= 1
        assert result.score_result.total_score < 60.0

    def test_violations_summary(self, engine, complex_mr_data):
        """测试违规摘要生成"""
        result = engine.analyze(complex_mr_data)
        summary = engine.get_violations_summary(result)

        assert summary["patient_id"] == "P005"
        assert summary["total_violations"] == result.violation_count
        assert len(summary["missing_fields"]) > 0
        assert len(summary["exclusion_violations"]) > 0
        assert len(summary["temporal_violations"]) > 0

    def test_analyze_minimal_mr_data(self, engine):
        """测试最小病历数据（只有 patient_id）"""
        result = engine.analyze({"patient_id": "P999"})

        assert result.patient_id == "P999"
        assert result.violation_count > 0
        assert len(result.missing_fields) > 0
        assert result.score_result.total_score < 50.0

    def test_score_breakdown(self, engine, missing_mr_data):
        """测试评分明细"""
        result = engine.analyze(missing_mr_data)

        assert hasattr(result.score_result, 'required_fields_score')
        assert hasattr(result.score_result, 'mutual_exclusion_score')
        assert hasattr(result.score_result, 'temporal_sequence_score')
        assert hasattr(result.score_result, 'missing_fields_count')
        assert hasattr(result.score_result, 'exclusion_violations_count')
        assert hasattr(result.score_result, 'temporal_violations_count')

        # 验证分数计算
        assert result.score_result.required_fields_score < 100.0
        # 完整病历部分无违规，得分应为 100
        assert result.score_result.mutual_exclusion_score == 100.0
        assert result.score_result.temporal_sequence_score == 100.0
