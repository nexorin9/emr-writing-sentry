"""互斥项检测器测试"""
import pytest

from src.mutual_exclusion_detector import MutualExclusionDetector
from src.models import ExclusionViolation
from rules.schema import MutualExclusionRule


@pytest.fixture
def me001_rule():
    """入院出院记录互斥规则"""
    return MutualExclusionRule(
        rule_id="me001",
        name="入院出院记录互斥",
        description="入院记录与出院记录不能同时为空（允许只有一种）",
        fields=["admission_record", "discharge_record"],
        severity="error",
        message="入院记录与出院记录不能同时为空，至少需要填写一种记录"
    )


@pytest.fixture
def me002_rule():
    """手术记录与同意书互斥规则"""
    return MutualExclusionRule(
        rule_id="me002",
        name="手术记录与同意书互斥",
        description="若有手术记录，则必须包含手术知情同意书",
        fields=["surgery_record", "surgery_informed_consent"],
        severity="error",
        message="手术记录存在时，必须包含手术知情同意书"
    )


@pytest.fixture
def detector(me001_rule, me002_rule):
    """创建检测器实例"""
    return MutualExclusionDetector(exclusion_rules=[me001_rule, me002_rule])


class TestMutualExclusionDetector:
    """互斥项检测器测试"""

    def test_me001_both_empty_violation(self, detector):
        """规则 me001：入院记录和出院记录都为空，违规"""
        mr_data = {
            "admission_record": None,
            "discharge_record": None
        }
        violations = detector.detect(mr_data)

        assert len(violations) == 1
        assert violations[0].rule_id == "me001"
        assert violations[0].fields == ["admission_record", "discharge_record"]

    def test_me001_admission_only_no_violation(self, detector):
        """规则 me001：只有入院记录，不违规"""
        mr_data = {
            "admission_record": "入院记录内容...",
            "discharge_record": None
        }
        violations = detector.detect(mr_data)

        me001_violations = [v for v in violations if v.rule_id == "me001"]
        assert len(me001_violations) == 0

    def test_me001_discharge_only_no_violation(self, detector):
        """规则 me001：只有出院记录，不违规"""
        mr_data = {
            "admission_record": None,
            "discharge_record": "出院记录内容..."
        }
        violations = detector.detect(mr_data)

        me001_violations = [v for v in violations if v.rule_id == "me001"]
        assert len(me001_violations) == 0

    def test_me001_both_present_no_violation(self, detector):
        """规则 me001：入院记录和出院记录都有，不违规"""
        mr_data = {
            "admission_record": "入院记录内容...",
            "discharge_record": "出院记录内容..."
        }
        violations = detector.detect(mr_data)

        me001_violations = [v for v in violations if v.rule_id == "me001"]
        assert len(me001_violations) == 0

    def test_me002_surgery_without_consent_violation(self, detector):
        """规则 me002：手术记录存在但知情同意书为空，违规"""
        mr_data = {
            "surgery_record": "手术记录内容...",
            "surgery_informed_consent": None
        }
        violations = detector.detect(mr_data)

        me002_violations = [v for v in violations if v.rule_id == "me002"]
        assert len(me002_violations) == 1
        assert me002_violations[0].rule_id == "me002"

    def test_me002_consent_without_surgery_no_violation(self, detector):
        """规则 me002：有知情同意书但无手术记录，不违规（允许只有同意书）"""
        mr_data = {
            "surgery_record": None,
            "surgery_informed_consent": "手术知情同意书内容..."
        }
        violations = detector.detect(mr_data)

        me002_violations = [v for v in violations if v.rule_id == "me002"]
        assert len(me002_violations) == 0

    def test_me002_both_empty_no_violation(self, detector):
        """规则 me002：手术记录和知情同意书都为空，不违规（允许无手术）"""
        mr_data = {
            "surgery_record": None,
            "surgery_informed_consent": None
        }
        violations = detector.detect(mr_data)

        me002_violations = [v for v in violations if v.rule_id == "me002"]
        assert len(me002_violations) == 0

    def test_me002_both_present_no_violation(self, detector):
        """规则 me002：手术记录和知情同意书都有，不违规"""
        mr_data = {
            "surgery_record": "手术记录内容...",
            "surgery_informed_consent": "手术知情同意书内容..."
        }
        violations = detector.detect(mr_data)

        me002_violations = [v for v in violations if v.rule_id == "me002"]
        assert len(me002_violations) == 0

    def test_empty_string_as_empty(self, detector):
        """空字符串视为空"""
        mr_data = {
            "admission_record": "",
            "discharge_record": ""
        }
        violations = detector.detect(mr_data)

        assert len(violations) == 1
        assert violations[0].rule_id == "me001"

    def test_mixed_violations(self, detector):
        """同时触发多个互斥规则"""
        mr_data = {
            "admission_record": None,
            "discharge_record": None,
            "surgery_record": "手术记录...",
            "surgery_informed_consent": None
        }
        violations = detector.detect(mr_data)

        assert len(violations) == 2
        rule_ids = {v.rule_id for v in violations}
        assert rule_ids == {"me001", "me002"}

    def test_no_violations(self, detector):
        """无违规情况"""
        mr_data = {
            "admission_record": "入院记录...",
            "discharge_record": "出院记录...",
            "surgery_record": None,
            "surgery_informed_consent": None
        }
        violations = detector.detect(mr_data)

        assert len(violations) == 0

    def test_unknown_rule_id_generic_handling(self):
        """未知规则ID使用通用互斥逻辑（所有字段都为空才违规）"""
        generic_rule = MutualExclusionRule(
            rule_id="unknown_rule",
            name="通用互斥规则",
            description="测试未知规则",
            fields=["field_a", "field_b"],
            severity="warning",
            message="field_a 和 field_b 不能同时为空"
        )
        detector = MutualExclusionDetector(exclusion_rules=[generic_rule])

        # 两个字段都为空 - 违规
        mr_data = {"field_a": None, "field_b": None}
        violations = detector.detect(mr_data)
        assert len(violations) == 1

        # 只有一个字段为空 - 不违规
        mr_data = {"field_a": "value", "field_b": None}
        violations = detector.detect(mr_data)
        assert len(violations) == 0

    def test_single_field_rule_no_violation(self):
        """单字段互斥规则不触发违规"""
        single_field_rule = MutualExclusionRule(
            rule_id="single_field",
            name="单字段规则",
            description="只有一个字段的规则",
            fields=["only_one_field"],
            severity="error",
            message="测试"
        )
        detector = MutualExclusionDetector(exclusion_rules=[single_field_rule])

        mr_data = {"only_one_field": None}
        violations = detector.detect(mr_data)

        assert len(violations) == 0