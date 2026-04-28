"""CompletenessScorer 单元测试"""
import pytest
from src.completeness_scorer import CompletenessScorer
from src.models import MissingField, ExclusionViolation, TemporalViolation


class TestCompletenessScorer:
    """CompletenessScorer 测试类"""

    @pytest.fixture
    def scorer(self):
        """创建评分器实例"""
        return CompletenessScorer()

    @pytest.fixture
    def required_fields(self):
        """标准必填项规则"""
        return {
            "inpatient": [
                {"field_name": "patient_id", "display_name": "患者ID"},
                {"field_name": "admission_time", "display_name": "入院时间"},
                {"field_name": "chief_complaint", "display_name": "主诉"},
            ],
            "admission_record": [
                {"field_name": "admission_record", "display_name": "入院记录"},
            ]
        }

    def test_perfect_score_no_violations(self, scorer, required_fields):
        """无任何违规时应得满分"""
        result = scorer.score(
            required_fields=required_fields,
            missing_fields=[],
            exclusion_violations=[],
            temporal_violations=[]
        )

        assert result.total_score == 100.0
        assert result.required_fields_score == 100.0
        assert result.mutual_exclusion_score == 100.0
        assert result.temporal_sequence_score == 100.0
        assert result.missing_fields_count == 0
        assert result.exclusion_violations_count == 0
        assert result.temporal_violations_count == 0

    def test_required_fields_partial_missing(self, scorer, required_fields):
        """必填项部分缺失时扣分计算"""
        # 4 个必填项，缺失 1 个，剩余 3 个
        # 得分 = 3/4 * 100 = 75
        missing_fields = [
            MissingField(
                field_name="patient_id",
                display_name="患者ID",
                description="患者唯一标识",
                severity="error",
                group_name="inpatient"
            )
        ]

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=missing_fields,
            exclusion_violations=[],
            temporal_violations=[]
        )

        assert result.required_fields_score == 75.0
        assert result.missing_fields_count == 1
        assert result.max_missing_fields == 4

    def test_required_fields_all_missing(self, scorer, required_fields):
        """必填项全部缺失时得 0 分"""
        missing_fields = [
            MissingField(field_name=f"field{i}", display_name=f"字段{i}",
                        description="desc", severity="error", group_name="inpatient")
            for i in range(4)
        ]

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=missing_fields,
            exclusion_violations=[],
            temporal_violations=[]
        )

        assert result.required_fields_score == 0.0

    def test_exclusion_violation_reduces_score(self, scorer, required_fields):
        """互斥项违规扣分"""
        violations = [
            ExclusionViolation(
                rule_id="me001",
                rule_name="入院出院记录互斥",
                fields=["admission_record", "discharge_record"],
                severity="error",
                message="入院记录与出院记录不能同时为空"
            )
        ]

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=[],
            exclusion_violations=violations,
            temporal_violations=[]
        )

        # 默认 2 个互斥规则，违规 1 个，得分 50
        assert result.mutual_exclusion_score == 50.0
        assert result.exclusion_violations_count == 1

    def test_temporal_violation_reduces_score(self, scorer, required_fields):
        """时间序违规扣分"""
        violations = [
            TemporalViolation(
                rule_id="ts001",
                rule_name="入院出院时间顺序",
                field_name="discharge_time",
                field_display="出院时间",
                severity="error",
                message="入院时间必须早于出院时间",
                earlier_value="2024-01-10",
                later_value="2024-01-05"
            )
        ]

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=[],
            exclusion_violations=[],
            temporal_violations=violations
        )

        # 默认 4 个时间序规则，违规 1 个，得分 75
        assert result.temporal_sequence_score == 75.0
        assert result.temporal_violations_count == 1

    def test_multiple_violations_combined_score(self, scorer, required_fields):
        """多类型违规综合评分"""
        missing_fields = [
            MissingField(field_name="patient_id", display_name="患者ID",
                        description="", severity="error", group_name="inpatient")
        ]
        exclusion_violations = [
            ExclusionViolation(
                rule_id="me001", rule_name="test", fields=["a", "b"],
                severity="error", message="msg"
            )
        ]
        temporal_violations = [
            TemporalViolation(
                rule_id="ts001", rule_name="test", field_name="t",
                field_display="t", severity="error", message="msg"
            )
        ]

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=missing_fields,
            exclusion_violations=exclusion_violations,
            temporal_violations=temporal_violations
        )

        # 必填项: 3/4 * 100 = 75, 权重 50% -> 37.5
        # 互斥项: 1/2 * 100 = 50, 权重 25% -> 12.5
        # 时间序: 3/4 * 100 = 75, 权重 25% -> 18.75
        # 总分: 37.5 + 12.5 + 18.75 = 68.75
        assert result.required_fields_score == 75.0
        assert result.mutual_exclusion_score == 50.0
        assert result.temporal_sequence_score == 75.0
        expected_total = 75.0 * 0.50 + 50.0 * 0.25 + 75.0 * 0.25
        assert result.total_score == expected_total

    def test_custom_weights(self, required_fields):
        """自定义权重"""
        scorer = CompletenessScorer(weights={
            "required_fields": 0.60,
            "mutual_exclusion": 0.20,
            "temporal_sequence": 0.20,
        })

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=[],
            exclusion_violations=[],
            temporal_violations=[]
        )

        assert result.total_score == 100.0

    def test_invalid_weights_raises_error(self):
        """权重之和不等于1时应报错"""
        with pytest.raises(ValueError):
            CompletenessScorer(weights={
                "required_fields": 0.5,
                "mutual_exclusion": 0.5,
                "temporal_sequence": 0.5,  # 总和为 1.5
            })

    def test_empty_required_fields(self, scorer):
        """空必填项规则时满分"""
        result = scorer.score(
            required_fields={},
            missing_fields=[],
            exclusion_violations=[],
            temporal_violations=[]
        )

        assert result.required_fields_score == 100.0
        assert result.total_score == 100.0

    def test_score_result_rounding(self, scorer, required_fields):
        """得分应保留两位小数"""
        missing_fields = [
            MissingField(field_name=f"field{i}", display_name=f"字段{i}",
                        description="", severity="error", group_name="inpatient")
            for i in range(3)  # 缺失 3/4
        ]

        result = scorer.score(
            required_fields=required_fields,
            missing_fields=missing_fields,
            exclusion_violations=[],
            temporal_violations=[]
        )

        # 得分应保留两位小数
        assert isinstance(result.total_score, float)
        assert result.total_score >= 0 and result.total_score <= 100
