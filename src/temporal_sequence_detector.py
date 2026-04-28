"""时间序检测器：检查病历中时间字段的逻辑顺序"""
from typing import List, Dict, Any, Optional
from datetime import datetime

from rules.schema import TemporalSequenceRule
from src.models import TemporalViolation


class TemporalSequenceDetector:
    """时间序检测器"""

    def __init__(self, temporal_rules: List[TemporalSequenceRule]):
        """
        初始化检测器

        Args:
            temporal_rules: 时间序规则列表
        """
        self.temporal_rules = temporal_rules

    def detect(self, mr_data: Dict[str, Any]) -> List[TemporalViolation]:
        """
        检测病历中的时间序违规

        Args:
            mr_data: 病历结构化数据，键为 field_name，值为字段值

        Returns:
            时间序违规列表
        """
        violations = []

        for rule in self.temporal_rules:
            # 处理字段对规则（earlier < later）
            if rule.field_pairs:
                for pair in rule.field_pairs:
                    earlier_field = pair.earlier
                    later_field = pair.later
                    earlier_display = pair.field_display_earlier or earlier_field
                    later_display = pair.field_display_later or later_field

                    earlier_value = mr_data.get(earlier_field)
                    later_value = mr_data.get(later_field)

                    # 两者都存在才检查
                    if earlier_value is not None and later_value is not None:
                        if not self._is_valid_time_order(earlier_value, later_value):
                            violations.append(TemporalViolation(
                                rule_id=rule.rule_id,
                                rule_name=rule.name,
                                field_name=later_field,
                                field_display=later_display,
                                severity=rule.severity,
                                message=self._format_message(rule.message, earlier_value, later_value, earlier_display, later_display),
                                earlier_value=str(earlier_value),
                                later_value=str(later_value)
                            ))

            # 处理单字段时间约束（如不允许未来时间）
            if rule.fields:
                for field_name in rule.fields:
                    field_value = mr_data.get(field_name)
                    if field_value is not None:
                        if not self._check_single_field_constraint(field_value, rule.allow_future):
                            violations.append(TemporalViolation(
                                rule_id=rule.rule_id,
                                rule_name=rule.name,
                                field_name=field_name,
                                field_display=field_name,
                                severity=rule.severity,
                                message=rule.message.format(value=field_value)
                            ))

        return violations

    def _is_valid_time_order(self, earlier_value: Any, later_value: Any) -> bool:
        """
        检查 earlier_value 是否早于 later_value

        Args:
            earlier_value: 较早时间的值
            later_value: 较晚时间的值

        Returns:
            True 如果 earlier < later，否则 False
        """
        try:
            # 尝试解析为 datetime 对象进行比较
            earlier_dt = self._parse_time(earlier_value)
            later_dt = self._parse_time(later_value)

            if earlier_dt is not None and later_dt is not None:
                return earlier_dt < later_dt
        except (ValueError, TypeError):
            pass

        # 如果无法解析为 datetime，作为字符串比较
        return str(earlier_value) < str(later_value)

    def _parse_time(self, value: Any) -> Optional[datetime]:
        """
        解析时间值为 datetime 对象

        Args:
            value: 时间值（字符串或 datetime 对象）

        Returns:
            datetime 对象，解析失败返回 None
        """
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            # 尝试多种时间格式
            formats = [
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
                "%Y/%m/%d %H:%M:%S",
                "%Y/%m/%d %H:%M",
                "%Y/%m/%d",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
        return None

    def _check_single_field_constraint(self, field_value: Any, allow_future: bool) -> bool:
        """
        检查单字段时间约束

        Args:
            field_value: 字段值
            allow_future: 是否允许未来时间

        Returns:
            True 如果符合约束，否则 False
        """
        if allow_future:
            return True

        try:
            dt = self._parse_time(field_value)
            if dt is not None:
                return dt <= datetime.now()
        except (ValueError, TypeError):
            pass

        return True  # 无法解析时默认通过

    def _format_message(
        self,
        message_template: str,
        earlier_value: Any,
        later_value: Any,
        earlier_display: str,
        later_display: str
    ) -> str:
        """
        格式化违规消息，替换占位符

        Args:
            message_template: 消息模板
            earlier_value: 较早时间的值
            later_value: 较晚时间的值
            earlier_display: 较早字段显示名
            later_display: 较晚字段显示名

        Returns:
            格式化后的消息
        """
        message = message_template
        message = message.replace("{" + earlier_display + "}", str(earlier_value))
        message = message.replace("{" + later_display + "}", str(later_value))
        message = message.replace("{earlier_value}", str(earlier_value))
        message = message.replace("{later_value}", str(later_value))
        message = message.replace("{surgery_time}", str(later_value))
        message = message.replace("{admission_time}", str(earlier_value))
        message = message.replace("{discharge_time}", str(later_value))
        message = message.replace("{progress_note_time}", str(later_value))
        return message

    @classmethod
    def from_yaml(cls, yaml_path: str) -> "TemporalSequenceDetector":
        """
        从 YAML 文件创建检测器

        Args:
            yaml_path: 规则 YAML 文件路径

        Returns:
            TemporalSequenceDetector 实例
        """
        from src.rule_parser import RuleParser
        parser = RuleParser()
        rules = parser.load_rules(yaml_path)
        return cls(temporal_rules=rules.temporal_sequence_rules)
