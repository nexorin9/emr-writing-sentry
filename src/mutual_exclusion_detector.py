"""互斥项检测器：检查病历中的互斥项规则违规"""
from typing import List, Dict, Any

from rules.schema import MutualExclusionRule
from src.models import ExclusionViolation


class MutualExclusionDetector:
    """互斥项检测器"""

    def __init__(self, exclusion_rules: List[MutualExclusionRule]):
        """
        初始化检测器

        Args:
            exclusion_rules: 互斥项规则列表
        """
        self.exclusion_rules = exclusion_rules

    def detect(self, mr_data: Dict[str, Any]) -> List[ExclusionViolation]:
        """
        检测病历中的互斥项违规

        Args:
            mr_data: 病历结构化数据，键为 field_name，值为字段值

        Returns:
            互斥项违规列表
        """
        violations = []

        for rule in self.exclusion_rules:
            violation = self._check_rule(mr_data, rule)
            if violation:
                violations.append(violation)

        return violations

    def _check_rule(self, mr_data: Dict[str, Any], rule: MutualExclusionRule) -> ExclusionViolation:
        """
        检查单条互斥规则

        Args:
            mr_data: 病历数据
            rule: 互斥规则

        Returns:
            如果违规返回 ExclusionViolation，否则返回 None
        """
        fields = rule.fields

        if len(fields) < 2:
            # 至少需要两个字段才能形成互斥关系
            return None

        # 获取各字段的值（空字符串和 None 都视为空）
        field_values = []
        for field in fields:
            value = mr_data.get(field)
            is_empty = value is None or value == ""
            field_values.append((field, is_empty))

        # 判断违规类型
        if rule.rule_id == "me001":
            # 规则 me001: 入院记录与出院记录不能同时为空
            # 两个字段都为空则违规
            all_empty = all(is_empty for _, is_empty in field_values)
            if all_empty:
                return ExclusionViolation(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    fields=fields,
                    severity=rule.severity,
                    message=rule.message
                )
        elif rule.rule_id == "me002":
            # 规则 me002: 手术记录存在时，必须包含手术知情同意书
            # 第一个字段（手术记录）有值，第二个字段（知情同意书）为空则违规
            first_field, first_empty = field_values[0]
            second_field, second_empty = field_values[1]
            if not first_empty and second_empty:
                return ExclusionViolation(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    fields=fields,
                    severity=rule.severity,
                    message=rule.message
                )
        else:
            # 通用互斥规则：所有字段都为空则违规
            all_empty = all(is_empty for _, is_empty in field_values)
            if all_empty:
                return ExclusionViolation(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    fields=fields,
                    severity=rule.severity,
                    message=rule.message
                )

        return None

    @classmethod
    def from_yaml(cls, yaml_path: str) -> "MutualExclusionDetector":
        """
        从 YAML 文件创建检测器

        Args:
            yaml_path: 规则 YAML 文件路径

        Returns:
            MutualExclusionDetector 实例
        """
        from src.rule_parser import RuleParser
        parser = RuleParser()
        rules = parser.load_rules(yaml_path)
        return cls(exclusion_rules=rules.mutual_exclusion_rules)