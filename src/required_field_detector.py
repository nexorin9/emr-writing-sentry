"""必填项检测器：检查病历必填项是否完整"""
from typing import List, Dict, Any

from rules.schema import RequiredFieldRule
from src.models import MissingField


class RequiredFieldDetector:
    """必填项检测器"""

    def __init__(self, required_rules: Dict[str, List[RequiredFieldRule]]):
        """
        初始化检测器

        Args:
            required_rules: 按分组组织的必填项规则字典
                           格式: {group_name: [RequiredFieldRule, ...]}
        """
        self.required_rules = required_rules

    def detect(self, mr_data: Dict[str, Any]) -> List[MissingField]:
        """
        检测病历中的缺失必填项

        Args:
            mr_data: 病历结构化数据，键为 field_name，值为字段值

        Returns:
            缺失字段列表
        """
        missing_fields = []

        for group_name, rules in self.required_rules.items():
            for rule in rules:
                field_name = rule.field_name
                # 检查字段是否缺失（不存在、值为 None 或空字符串）
                if field_name not in mr_data or mr_data[field_name] is None or mr_data[field_name] == "":
                    missing_fields.append(MissingField(
                        field_name=field_name,
                        display_name=rule.display_name,
                        description=rule.description,
                        severity=rule.severity,
                        group_name=group_name
                    ))

        return missing_fields

    @classmethod
    def from_yaml(cls, yaml_path: str) -> "RequiredFieldDetector":
        """
        从 YAML 文件创建检测器

        Args:
            yaml_path: 规则 YAML 文件路径

        Returns:
            RequiredFieldDetector 实例
        """
        from src.rule_parser import RuleParser
        parser = RuleParser()
        rules = parser.load_rules(yaml_path)
        return cls(required_rules=rules.required_fields)
