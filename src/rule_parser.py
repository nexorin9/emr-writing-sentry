"""质控规则解析器 - 从 YAML 文件加载和解析质控规则"""
import yaml
from pathlib import Path
from typing import Dict, List, Any
from rules.schema import (
    ClinicalNoteRules,
    RequiredFieldRule,
    RequiredFieldsGroup,
    MutualExclusionRule,
    TemporalSequenceRule,
)


class RuleParser:
    """质控规则解析器"""

    def __init__(self):
        self._rules: Dict[str, ClinicalNoteRules] = {}

    def load_rules(self, yaml_path: str) -> ClinicalNoteRules:
        """
        从 YAML 文件加载质控规则

        Args:
            yaml_path: 规则 YAML 文件路径

        Returns:
            ClinicalNoteRules: 解析后的规则对象

        Raises
            FileNotFoundError: 文件不存在
            ValueError: 规则格式错误
        """
        # 先检查缓存
        if yaml_path in self._rules:
            return self._rules[yaml_path]

        path = Path(yaml_path)
        if not path.exists():
            raise FileNotFoundError(f"规则文件不存在: {yaml_path}")

        with open(path, 'r', encoding='utf-8') as f:
            raw_data = yaml.safe_load(f)

        if not raw_data:
            raise ValueError(f"规则文件为空: {yaml_path}")

        # 解析必填项规则
        required_fields = self._parse_required_fields(raw_data.get('required_fields', {}))

        # 解析互斥项规则
        mutual_exclusion_rules = self._parse_mutual_exclusion_rules(
            raw_data.get('mutual_exclusion_rules', [])
        )

        # 解析时间序规则
        temporal_sequence_rules = self._parse_temporal_sequence_rules(
            raw_data.get('temporal_sequence_rules', [])
        )

        rules = ClinicalNoteRules(
            required_fields=required_fields,
            mutual_exclusion_rules=mutual_exclusion_rules,
            temporal_sequence_rules=temporal_sequence_rules
        )

        # 缓存
        self._rules[yaml_path] = rules
        return rules

    def _parse_required_fields(self, raw: Dict[str, Any]) -> Dict[str, List[RequiredFieldRule]]:
        """解析必填项规则"""
        result = {}
        for group_name, fields in raw.items():
            result[group_name] = [
                RequiredFieldRule(
                    field_name=f.get('field_name', ''),
                    display_name=f.get('display_name', ''),
                    description=f.get('description', ''),
                    severity=f.get('severity', 'warning')
                )
                for f in fields
            ]
        return result

    def _parse_mutual_exclusion_rules(self, raw: List[Dict]) -> List[MutualExclusionRule]:
        """解析互斥项规则"""
        return [
            MutualExclusionRule(
                rule_id=r.get('rule_id', ''),
                name=r.get('name', ''),
                description=r.get('description', ''),
                fields=r.get('fields', []),
                severity=r.get('severity', 'warning'),
                message=r.get('message', '')
            )
            for r in raw
        ]

    def _parse_temporal_sequence_rules(self, raw: List[Dict]) -> List[TemporalSequenceRule]:
        """解析时间序规则"""
        result = []
        for r in raw:
            from rules.schema import FieldPair
            field_pairs = [
                FieldPair(
                    earlier=fp.get('earlier', ''),
                    later=fp.get('later', ''),
                    field_display_earlier=fp.get('field_display_earlier'),
                    field_display_later=fp.get('field_display_later')
                )
                for fp in r.get('field_pairs', [])
            ]

            result.append(TemporalSequenceRule(
                rule_id=r.get('rule_id', ''),
                name=r.get('name', ''),
                description=r.get('description', ''),
                field_pairs=field_pairs if field_pairs else None,
                fields=r.get('fields'),
                allow_future=r.get('allow_future', True),
                severity=r.get('severity', 'warning'),
                message=r.get('message', '')
            ))
        return result

    def get_cached_rules(self, yaml_path: str) -> ClinicalNoteRules | None:
        """获取缓存的规则"""
        return self._rules.get(yaml_path)

    def clear_cache(self):
        """清空缓存"""
        self._rules.clear()
