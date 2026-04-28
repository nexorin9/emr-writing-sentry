"""规则编排引擎：整合必填项、互斥项、时间序三个检测器，提供统一的分析接口"""
from typing import Dict, Any, List, Optional
from pathlib import Path

from rules.schema import ClinicalNoteRules
from src.rule_parser import RuleParser
from src.required_field_detector import RequiredFieldDetector
from src.mutual_exclusion_detector import MutualExclusionDetector
from src.temporal_sequence_detector import TemporalSequenceDetector
from src.completeness_scorer import CompletenessScorer
from src.models import (
    MissingField,
    ExclusionViolation,
    TemporalViolation,
    ScoreResult,
    AnalysisResult
)


class RuleEngine:
    """规则编排引擎，整合三个检测器"""

    def __init__(
        self,
        required_field_detector: RequiredFieldDetector,
        mutual_exclusion_detector: MutualExclusionDetector,
        temporal_sequence_detector: TemporalSequenceDetector,
        completeness_scorer: CompletenessScorer,
        required_rules: Dict[str, List],
        rules: ClinicalNoteRules
    ):
        """
        初始化规则引擎

        Args:
            required_field_detector: 必填项检测器
            mutual_exclusion_detector: 互斥项检测器
            temporal_sequence_detector: 时间序检测器
            completeness_scorer: 完整性评分器
            required_rules: 必填项规则字典（用于评分器计算最大值）
            rules: 完整规则对象
        """
        self.required_field_detector = required_field_detector
        self.mutual_exclusion_detector = mutual_exclusion_detector
        self.temporal_sequence_detector = temporal_sequence_detector
        self.completeness_scorer = completeness_scorer
        self.required_rules = required_rules
        self.rules = rules

    @classmethod
    def from_yaml(cls, yaml_path: str) -> "RuleEngine":
        """
        从 YAML 文件创建规则引擎

        Args:
            yaml_path: 规则 YAML 文件路径

        Returns:
            RuleEngine 实例
        """
        # 解析规则
        parser = RuleParser()
        rules = parser.load_rules(yaml_path)

        # 创建各检测器
        required_field_detector = RequiredFieldDetector(
            required_rules=rules.required_fields
        )
        mutual_exclusion_detector = MutualExclusionDetector(
            exclusion_rules=rules.mutual_exclusion_rules
        )
        temporal_sequence_detector = TemporalSequenceDetector(
            temporal_rules=rules.temporal_sequence_rules
        )
        completeness_scorer = CompletenessScorer()

        return cls(
            required_field_detector=required_field_detector,
            mutual_exclusion_detector=mutual_exclusion_detector,
            temporal_sequence_detector=temporal_sequence_detector,
            completeness_scorer=completeness_scorer,
            required_rules=rules.required_fields,
            rules=rules
        )

    def analyze(self, mr_data: Dict[str, Any]) -> AnalysisResult:
        """
        对病历进行完整分析

        Args:
            mr_data: 病历结构化数据，键为字段名，值为字段值
                     必须包含 patient_id 字段

        Returns:
            AnalysisResult 包含所有违规和评分
        """
        # 提取患者ID
        patient_id = mr_data.get("patient_id", "unknown")

        # 执行三个检测器
        missing_fields = self.required_field_detector.detect(mr_data)
        exclusion_violations = self.mutual_exclusion_detector.detect(mr_data)
        temporal_violations = self.temporal_sequence_detector.detect(mr_data)

        # 计算评分
        score_result = self.completeness_scorer.score(
            required_fields=self.required_rules,
            missing_fields=missing_fields,
            exclusion_violations=exclusion_violations,
            temporal_violations=temporal_violations
        )

        return AnalysisResult(
            patient_id=patient_id,
            score_result=score_result,
            missing_fields=missing_fields,
            exclusion_violations=exclusion_violations,
            temporal_violations=temporal_violations
        )

    def get_violations_summary(self, result: AnalysisResult) -> Dict[str, Any]:
        """
        获取违规摘要（便于日志和调试）

        Args:
            result: 分析结果

        Returns:
            违规摘要字典
        """
        return {
            "patient_id": result.patient_id,
            "total_violations": result.violation_count,
            "missing_fields": [
                {
                    "field": f.field_name,
                    "display": f.display_name,
                    "severity": f.severity
                }
                for f in result.missing_fields
            ],
            "exclusion_violations": [
                {
                    "rule_id": v.rule_id,
                    "rule_name": v.rule_name,
                    "fields": v.fields,
                    "severity": v.severity
                }
                for v in result.exclusion_violations
            ],
            "temporal_violations": [
                {
                    "rule_id": v.rule_id,
                    "rule_name": v.rule_name,
                    "field": v.field_name,
                    "message": v.message
                }
                for v in result.temporal_violations
            ]
        }
