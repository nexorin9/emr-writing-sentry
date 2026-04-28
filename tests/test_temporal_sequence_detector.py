"""时间序检测器单元测试"""
import pytest
from datetime import datetime, timedelta

from src.temporal_sequence_detector import TemporalSequenceDetector
from rules.schema import TemporalSequenceRule, FieldPair


class TestTemporalSequenceDetector:
    """时间序检测器测试类"""

    @pytest.fixture
    def temporal_rules(self):
        """时间序规则 fixtures"""
        return [
            TemporalSequenceRule(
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
                message="入院时间 {earlier_value} 必须早于出院时间 {later_value}"
            ),
            TemporalSequenceRule(
                rule_id="ts002",
                name="手术时间顺序",
                description="手术时间必须在入院时间和出院时间之间",
                field_pairs=[
                    FieldPair(
                        earlier="admission_time",
                        later="surgery_time",
                        field_display_earlier="入院时间",
                        field_display_later="手术时间"
                    ),
                    FieldPair(
                        earlier="surgery_time",
                        later="discharge_time",
                        field_display_earlier="手术时间",
                        field_display_later="出院时间"
                    )
                ],
                severity="error",
                message="手术时间 {surgery_time} 必须在入院时间 {admission_time} 和出院时间 {discharge_time} 之间"
            ),
            TemporalSequenceRule(
                rule_id="ts003",
                name="体温记录时间约束",
                description="体温记录时间不能超过当前系统时间",
                fields=["vital_signs_temperature"],
                allow_future=False,
                severity="warning",
                message="体温记录时间 {value} 超过当前时间，请核实"
            ),
            TemporalSequenceRule(
                rule_id="ts004",
                name="病程记录时间顺序",
                description="病程记录时间必须在入院后，出院前",
                field_pairs=[
                    FieldPair(
                        earlier="admission_time",
                        later="progress_note_time",
                        field_display_earlier="入院时间",
                        field_display_later="病程记录时间"
                    ),
                    FieldPair(
                        earlier="progress_note_time",
                        later="discharge_time",
                        field_display_earlier="病程记录时间",
                        field_display_later="出院时间"
                    )
                ],
                severity="warning",
                message="病程记录时间 {progress_note_time} 必须在入院时间 {admission_time} 和出院时间 {discharge_time} 之间"
            )
        ]

    @pytest.fixture
    def detector(self, temporal_rules):
        """检测器 fixture"""
        return TemporalSequenceDetector(temporal_rules)

    def test_valid_time_order(self, detector):
        """测试时间序正确的情况"""
        mr_data = {
            "admission_time": "2024-01-01 10:00:00",
            "discharge_time": "2024-01-10 10:00:00",
            "surgery_time": "2024-01-05 14:00:00",
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 0

    def test_invalid_admission_discharge_order(self, detector):
        """测试入院时间晚于出院时间（违规）"""
        mr_data = {
            "admission_time": "2024-01-10 10:00:00",
            "discharge_time": "2024-01-01 10:00:00",
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 1
        assert violations[0].rule_id == "ts001"
        assert violations[0].field_name == "discharge_time"

    def test_surgery_before_admission(self, detector):
        """测试手术时间早于入院时间（违规）"""
        mr_data = {
            "admission_time": "2024-01-10 10:00:00",
            "discharge_time": "2024-01-15 10:00:00",
            "surgery_time": "2024-01-01 14:00:00",
        }
        violations = detector.detect(mr_data)
        # 手术早于入院，违规
        assert len(violations) == 1
        assert violations[0].rule_id == "ts002"

    def test_surgery_after_discharge(self, detector):
        """测试手术时间晚于出院时间（违规）"""
        mr_data = {
            "admission_time": "2024-01-01 10:00:00",
            "discharge_time": "2024-01-10 10:00:00",
            "surgery_time": "2024-01-15 14:00:00",
        }
        violations = detector.detect(mr_data)
        # 手术晚于出院，违规
        assert len(violations) == 1
        assert violations[0].rule_id == "ts002"

    def test_surgery_time_valid(self, detector):
        """测试手术时间在入院和出院之间（正确）"""
        mr_data = {
            "admission_time": "2024-01-01 10:00:00",
            "discharge_time": "2024-01-10 10:00:00",
            "surgery_time": "2024-01-05 14:00:00",
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 0

    def test_missing_time_fields(self, detector):
        """测试缺失时间字段（不触发违规）"""
        mr_data = {
            "admission_time": "2024-01-01 10:00:00",
            # 缺少 discharge_time
        }
        violations = detector.detect(mr_data)
        # 字段缺失时不检查，不算违规
        assert len(violations) == 0

    def test_single_field_future_time_violation(self, detector):
        """测试单字段未来时间违规（体温记录为未来时间）"""
        future_time = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        mr_data = {
            "vital_signs_temperature": future_time
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 1
        assert violations[0].rule_id == "ts003"

    def test_single_field_past_time_valid(self, detector):
        """测试单字段过去时间（正确）"""
        past_time = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        mr_data = {
            "vital_signs_temperature": past_time
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 0

    def test_progress_note_valid(self, detector):
        """测试病程记录时间在合理范围内（正确）"""
        mr_data = {
            "admission_time": "2024-01-01 10:00:00",
            "discharge_time": "2024-01-10 10:00:00",
            "progress_note_time": "2024-01-05 14:00:00",
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 0

    def test_progress_note_before_admission(self, detector):
        """测试病程记录时间早于入院时间（违规）"""
        mr_data = {
            "admission_time": "2024-01-05 10:00:00",
            "discharge_time": "2024-01-10 10:00:00",
            "progress_note_time": "2024-01-01 14:00:00",
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 1
        assert violations[0].rule_id == "ts004"

    def test_complex_multiple_violations(self, detector):
        """测试多种违规复合场景"""
        mr_data = {
            "admission_time": "2024-01-10 10:00:00",
            "discharge_time": "2024-01-01 10:00:00",  # 晚于入院
            "surgery_time": "2024-01-15 14:00:00",     # 晚于出院
        }
        violations = detector.detect(mr_data)
        # ts001: 入院 > 出院
        # ts002: 手术 > 出院 (surgery_time > discharge_time since discharge is already wrong)
        assert len(violations) == 2
        assert {v.rule_id for v in violations} == {"ts001", "ts002"}

    def test_parse_time_formats(self, detector):
        """测试多种时间格式解析"""
        # 测试 YYYY-MM-DD HH:MM:SS
        assert detector._parse_time("2024-01-01 10:00:00") is not None
        # 测试 YYYY-MM-DD
        assert detector._parse_time("2024-01-01") is not None
        # 测试 YYYY/MM/DD
        assert detector._parse_time("2024/01/01") is not None
        # 测试无效格式
        assert detector._parse_time("invalid") is None

    def test_empty_mr_data(self, detector):
        """测试空病历数据"""
        violations = detector.detect({})
        assert len(violations) == 0

    def test_severity_preserved(self, detector):
        """测试严重程度正确保留"""
        mr_data = {
            "admission_time": "2024-01-10 10:00:00",
            "discharge_time": "2024-01-01 10:00:00",
        }
        violations = detector.detect(mr_data)
        assert len(violations) == 1
        assert violations[0].severity == "error"
