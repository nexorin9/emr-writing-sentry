"""质控分析结果的数据结构"""
from typing import List, Optional
from dataclasses import dataclass, field


@dataclass
class MissingField:
    """缺失字段"""
    field_name: str
    display_name: str
    description: str
    severity: str
    group_name: str = ""


@dataclass
class ExclusionViolation:
    """互斥项违规"""
    rule_id: str
    rule_name: str
    fields: List[str]
    severity: str
    message: str


@dataclass
class TemporalViolation:
    """时间序违规"""
    rule_id: str
    rule_name: str
    field_name: str
    field_display: str
    severity: str
    message: str
    earlier_value: Optional[str] = None
    later_value: Optional[str] = None


@dataclass
class ScoreResult:
    """评分结果"""
    total_score: float  # 0-100
    required_fields_score: float  # 必填项得分
    mutual_exclusion_score: float  # 互斥项得分
    temporal_sequence_score: float  # 时间序得分
    missing_fields_count: int
    exclusion_violations_count: int
    temporal_violations_count: int
    max_missing_fields: int
    max_exclusion_violations: int
    max_temporal_violations: int


@dataclass
class AnalysisResult:
    """完整分析结果"""
    patient_id: str
    score_result: ScoreResult
    missing_fields: List[MissingField] = field(default_factory=list)
    exclusion_violations: List[ExclusionViolation] = field(default_factory=list)
    temporal_violations: List[TemporalViolation] = field(default_factory=list)

    @property
    def violation_count(self) -> int:
        return len(self.missing_fields) + len(self.exclusion_violations) + len(self.temporal_violations)
