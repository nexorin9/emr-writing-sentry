"""必填项检测器测试"""
import pytest
from rules.schema import RequiredFieldRule, ClinicalNoteRules
from src.required_field_detector import RequiredFieldDetector
from src.rule_parser import RuleParser


class TestRequiredFieldDetector:
    """必填项检测器测试"""

    @pytest.fixture
    def sample_rules(self):
        """示例必填项规则"""
        return {
            "inpatient": [
                RequiredFieldRule(
                    field_name="patient_id",
                    display_name="患者ID",
                    description="患者唯一标识",
                    severity="error"
                ),
                RequiredFieldRule(
                    field_name="admission_time",
                    display_name="入院时间",
                    description="患者入院时间",
                    severity="error"
                ),
                RequiredFieldRule(
                    field_name="chief_complaint",
                    display_name="主诉",
                    description="患者主要不适症状",
                    severity="error"
                ),
            ],
            "discharge_record": [
                RequiredFieldRule(
                    field_name="discharge_record",
                    display_name="出院记录",
                    description="出院记录文书",
                    severity="error"
                ),
            ]
        }

    @pytest.fixture
    def complete_mr_data(self):
        """完整病历数据（无缺失）"""
        return {
            "patient_id": "P12345",
            "admission_time": "2026-01-15 10:00:00",
            "chief_complaint": "腹痛3天",
            "discharge_record": "患者好转出院",
        }

    @pytest.fixture
    def missing_mr_data(self):
        """缺必填项病历数据"""
        return {
            "patient_id": "P12345",
            # 缺少 admission_time
            "chief_complaint": "腹痛3天",
            # 缺少 discharge_record
        }

    @pytest.fixture
    def empty_mr_data(self):
        """空病历数据（全部缺失）"""
        return {}

    def test_detect_complete_record(self, sample_rules, complete_mr_data):
        """测试完整病历（无缺失）"""
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(complete_mr_data)
        assert len(missing) == 0

    def test_detect_missing_fields(self, sample_rules, missing_mr_data):
        """测试缺项病历"""
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(missing_mr_data)

        assert len(missing) == 2
        field_names = [m.field_name for m in missing]
        assert "admission_time" in field_names
        assert "discharge_record" in field_names

    def test_detect_all_missing(self, sample_rules, empty_mr_data):
        """测试全部缺失"""
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(empty_mr_data)

        assert len(missing) == 4
        field_names = [m.field_name for m in missing]
        assert "patient_id" in field_names
        assert "admission_time" in field_names
        assert "chief_complaint" in field_names
        assert "discharge_record" in field_names

    def test_missing_field_properties(self, sample_rules, missing_mr_data):
        """测试缺失项属性正确"""
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(missing_mr_data)

        # 检查 admission_time 缺失项属性
        admission_missing = next(m for m in missing if m.field_name == "admission_time")
        assert admission_missing.display_name == "入院时间"
        assert admission_missing.severity == "error"
        assert admission_missing.group_name == "inpatient"

    def test_detect_with_none_value(self, sample_rules):
        """测试字段值为 None 视为缺失"""
        mr_data = {
            "patient_id": "P12345",
            "admission_time": None,  # None 视为缺失
            "chief_complaint": "腹痛3天",
            "discharge_record": "有记录",
        }
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(mr_data)

        assert len(missing) == 1
        assert missing[0].field_name == "admission_time"

    def test_detect_with_empty_string(self, sample_rules):
        """测试字段值为空字符串视为缺失"""
        mr_data = {
            "patient_id": "P12345",
            "admission_time": "",  # 空字符串视为缺失
            "chief_complaint": "腹痛3天",
            "discharge_record": "有记录",
        }
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(mr_data)

        assert len(missing) == 1
        assert missing[0].field_name == "admission_time"

    def test_detect_with_extra_fields(self, sample_rules, complete_mr_data):
        """测试病历包含额外字段不受影响"""
        mr_data = complete_mr_data.copy()
        mr_data["extra_field"] = "额外字段值"  # 不在规则中的字段
        detector = RequiredFieldDetector(sample_rules)
        missing = detector.detect(mr_data)
        assert len(missing) == 0

    def test_from_yaml(self):
        """测试从 YAML 文件创建检测器"""
        detector = RequiredFieldDetector.from_yaml("rules/clinical_note_rules.yaml")
        assert detector is not None
        assert len(detector.required_rules) > 0

        # 验证 inpatient 分组存在
        assert "inpatient" in detector.required_rules
        inpatient_rules = detector.required_rules["inpatient"]
        assert len(inpatient_rules) > 0
        assert any(r.field_name == "patient_id" for r in inpatient_rules)
