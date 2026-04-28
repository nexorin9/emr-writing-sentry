"""测试质控规则 Schema 解析正确性"""
import pytest
from rules.schema import (
    RequiredFieldRule,
    MutualExclusionRule,
    TemporalSequenceRule,
    FieldPair,
    ClinicalNoteRules
)


def test_required_field_rule_model():
    """测试必填项规则模型"""
    rule = RequiredFieldRule(
        field_name="chief_complaint",
        display_name="主诉",
        description="患者主要不适症状",
        severity="error"
    )
    assert rule.field_name == "chief_complaint"
    assert rule.display_name == "主诉"
    assert rule.severity == "error"


def test_mutual_exclusion_rule_model():
    """测试互斥项规则模型"""
    rule = MutualExclusionRule(
        rule_id="me001",
        name="入院出院记录互斥",
        description="入院记录与出院记录不能同时为空",
        fields=["admission_record", "discharge_record"],
        severity="error",
        message="入院记录与出院记录不能同时为空"
    )
    assert rule.rule_id == "me001"
    assert len(rule.fields) == 2
    assert "admission_record" in rule.fields


def test_field_pair_model():
    """测试字段对模型"""
    pair = FieldPair(
        earlier="admission_time",
        later="discharge_time",
        field_display_earlier="入院时间",
        field_display_later="出院时间"
    )
    assert pair.earlier == "admission_time"
    assert pair.later == "discharge_time"


def test_temporal_sequence_rule_model():
    """测试时间序规则模型"""
    rule = TemporalSequenceRule(
        rule_id="ts001",
        name="入院出院时间顺序",
        description="入院时间必须早于出院时间",
        field_pairs=[
            FieldPair(
                earlier="admission_time",
                later="discharge_time",
                field_display_earlier="入院时间",
                field_display_later="出院时间"
            )
        ],
        severity="error",
        message="入院时间必须早于出院时间"
    )
    assert rule.rule_id == "ts001"
    assert len(rule.field_pairs) == 1
    assert rule.field_pairs[0].earlier == "admission_time"


def test_clinical_note_rules_model():
    """测试完整规则结构模型"""
    rules = ClinicalNoteRules(
        required_fields={
            "inpatient": [
                {
                    "field_name": "patient_id",
                    "display_name": "患者ID",
                    "description": "患者唯一标识",
                    "severity": "error"
                }
            ]
        },
        mutual_exclusion_rules=[
            {
                "rule_id": "me001",
                "name": "入院出院记录互斥",
                "description": "入院记录与出院记录不能同时为空",
                "fields": ["admission_record", "discharge_record"],
                "severity": "error",
                "message": "入院记录与出院记录不能同时为空"
            }
        ],
        temporal_sequence_rules=[
            {
                "rule_id": "ts001",
                "name": "入院出院时间顺序",
                "description": "入院时间必须早于出院时间",
                "field_pairs": [
                    {
                        "earlier": "admission_time",
                        "later": "discharge_time",
                        "field_display_earlier": "入院时间",
                        "field_display_later": "出院时间"
                    }
                ],
                "severity": "error",
                "message": "入院时间必须早于出院时间"
            }
        ]
    )
    assert "inpatient" in rules.required_fields
    assert len(rules.mutual_exclusion_rules) == 1
    assert len(rules.temporal_sequence_rules) == 1


def test_severity_validation():
    """测试 severity 字段只能是 error 或 warning"""
    with pytest.raises(ValueError):
        RequiredFieldRule(
            field_name="test",
            display_name="测试",
            description="测试字段",
            severity="critical"
        )


def test_required_fields_group_validation():
    """测试必填项分组验证"""
    rules = ClinicalNoteRules(
        required_fields={},
        mutual_exclusion_rules=[],
        temporal_sequence_rules=[]
    )
    assert rules.required_fields == {}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
