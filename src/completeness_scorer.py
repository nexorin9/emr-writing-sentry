"""完整性评分器：综合三个检测器的结果，计算病历完整性得分"""
from typing import List

from src.models import (
    MissingField,
    ExclusionViolation,
    TemporalViolation,
    ScoreResult
)


class CompletenessScorer:
    """完整性评分器"""

    # 评分权重配置
    DEFAULT_WEIGHTS = {
        "required_fields": 0.50,      # 必填项权重 50%
        "mutual_exclusion": 0.25,     # 互斥项权重 25%
        "temporal_sequence": 0.25,   # 时间序权重 25%
    }

    def __init__(self, weights: dict = None):
        """
        初始化评分器

        Args:
            weights: 各维度权重配置，默认 50%/25%/25%
        """
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()
        # 确保权重之和为 1
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"权重之和必须为 1.0，当前为 {total}")

    def score(
        self,
        required_fields: dict,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation]
    ) -> ScoreResult:
        """
        计算病历完整性得分

        Args:
            required_fields: 必填项规则字典 {group_name: [rule, ...]}
            missing_fields: 缺失字段列表
            exclusion_violations: 互斥项违规列表
            temporal_violations: 时间序违规列表

        Returns:
            ScoreResult 包含总分和各维度明细
        """
        # 计算各维度最大值
        max_missing = self._count_max_required(required_fields)
        max_exclusion = self._count_max_exclusion(required_fields)
        max_temporal = self._count_max_temporal(required_fields)

        # 计算各维度得分
        required_fields_score = self._calculate_required_score(
            max_missing, len(missing_fields)
        )
        mutual_exclusion_score = self._calculate_violation_score(
            max_exclusion, len(exclusion_violations)
        )
        temporal_sequence_score = self._calculate_violation_score(
            max_temporal, len(temporal_violations)
        )

        # 综合得分
        total_score = (
            required_fields_score * self.weights["required_fields"]
            + mutual_exclusion_score * self.weights["mutual_exclusion"]
            + temporal_sequence_score * self.weights["temporal_sequence"]
        )

        return ScoreResult(
            total_score=round(total_score, 2),
            required_fields_score=round(required_fields_score, 2),
            mutual_exclusion_score=round(mutual_exclusion_score, 2),
            temporal_sequence_score=round(temporal_sequence_score, 2),
            missing_fields_count=len(missing_fields),
            exclusion_violations_count=len(exclusion_violations),
            temporal_violations_count=len(temporal_violations),
            max_missing_fields=max_missing,
            max_exclusion_violations=max_exclusion,
            max_temporal_violations=max_temporal
        )

    def _count_max_required(self, required_fields: dict) -> int:
        """统计必填项总数"""
        total = 0
        for rules in required_fields.values():
            total += len(rules)
        return total

    def _count_max_exclusion(self, required_fields: dict) -> int:
        """
        统计互斥规则数（简化：按规则文件中的互斥规则数）
        这里基于规则结构估算，实际应由规则引擎提供
        """
        # 默认返回规则数，实际由调用方通过参数传入更准确
        return 2  # 默认 me001, me002

    def _count_max_temporal(self, required_fields: dict) -> int:
        """
        统计时间序规则数（简化：按规则文件中的时间序规则数）
        这里基于规则结构估算，实际应由规则引擎提供
        """
        return 4  # 默认 ts001, ts002, ts003, ts004

    def _calculate_required_score(self, max_count: int, missing_count: int) -> float:
        """
        计算必填项得分

        规则：无缺失得 100 分，每缺失一项扣分
        扣分 = 100 / max_count（每项平均扣分）
        """
        if max_count == 0:
            return 100.0

        # 无缺失得满分
        if missing_count == 0:
            return 100.0

        # 有缺失：计算剩余百分比
        remaining = max_count - missing_count
        score = (remaining / max_count) * 100
        return max(0.0, score)

    def _calculate_violation_score(self, max_count: int, violation_count: int) -> float:
        """
        计算违规项得分（互斥项、时间序）

        规则：无违规得 100 分，每违规一次扣分
        """
        if max_count == 0:
            return 100.0

        if violation_count == 0:
            return 100.0

        remaining = max_count - violation_count
        score = (remaining / max_count) * 100
        return max(0.0, score)
