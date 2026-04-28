"""质控规则解析器测试"""
import pytest
import tempfile
import os
from pathlib import Path

from src.rule_parser import RuleParser


@pytest.fixture
def sample_rules_yaml():
    """创建临时规则 YAML 文件"""
    content = """required_fields:
  inpatient:
    - field_name: patient_id
      display_name: 患者ID
      description: 患者唯一标识
      severity: error
    - field_name: admission_time
      display_name: 入院时间
      description: 患者入院时间
      severity: error

mutual_exclusion_rules:
  - rule_id: me001
    name: 入院出院记录互斥
    description: 入院记录与出院记录不能同时为空
    fields:
      - admission_record
      - discharge_record
    severity: error
    message: "入院记录与出院记录不能同时为空"

temporal_sequence_rules:
  - rule_id: ts001
    name: 入院出院时间顺序
    description: 入院时间必须早于出院时间
    field_pairs:
      - earlier: admission_time
        later: discharge_time
        field_display_earlier: 入院时间
        field_display_later: 出院时间
    severity: error
    message: "入院时间必须早于出院时间"
"""
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8')
    f.write(content)
    f.flush()
    f.close()
    yield f.name
    if os.path.exists(f.name):
        os.unlink(f.name)


@pytest.fixture
def empty_rules_yaml():
    """创建空规则文件"""
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8')
    f.write("")
    f.close()
    yield f.name
    if os.path.exists(f.name):
        os.unlink(f.name)


class TestRuleParser:
    def test_load_rules_success(self, sample_rules_yaml):
        """测试成功加载规则"""
        parser = RuleParser()
        rules = parser.load_rules(sample_rules_yaml)

        # 验证必填项
        assert 'inpatient' in rules.required_fields
        assert len(rules.required_fields['inpatient']) == 2
        assert rules.required_fields['inpatient'][0].field_name == 'patient_id'
        assert rules.required_fields['inpatient'][0].display_name == '患者ID'
        assert rules.required_fields['inpatient'][0].severity == 'error'

        # 验证互斥项
        assert len(rules.mutual_exclusion_rules) == 1
        assert rules.mutual_exclusion_rules[0].rule_id == 'me001'
        assert rules.mutual_exclusion_rules[0].name == '入院出院记录互斥'
        assert rules.mutual_exclusion_rules[0].fields == ['admission_record', 'discharge_record']

        # 验证时间序
        assert len(rules.temporal_sequence_rules) == 1
        assert rules.temporal_sequence_rules[0].rule_id == 'ts001'
        assert len(rules.temporal_sequence_rules[0].field_pairs) == 1
        assert rules.temporal_sequence_rules[0].field_pairs[0].earlier == 'admission_time'

    def test_load_rules_file_not_found(self):
        """测试文件不存在"""
        parser = RuleParser()
        with pytest.raises(FileNotFoundError):
            parser.load_rules('/nonexistent/path/rules.yaml')

    def test_load_rules_empty_file(self, empty_rules_yaml):
        """测试空文件"""
        parser = RuleParser()
        with pytest.raises(ValueError, match="规则文件为空"):
            parser.load_rules(empty_rules_yaml)

    def test_load_rules_caching(self, sample_rules_yaml):
        """测试规则缓存"""
        parser = RuleParser()
        rules1 = parser.load_rules(sample_rules_yaml)
        rules2 = parser.load_rules(sample_rules_yaml)

        # 两次加载返回同一对象（缓存）
        assert rules1 is rules2

    def test_get_cached_rules(self, sample_rules_yaml):
        """测试获取缓存规则"""
        parser = RuleParser()
        assert parser.get_cached_rules(sample_rules_yaml) is None

        parser.load_rules(sample_rules_yaml)
        cached = parser.get_cached_rules(sample_rules_yaml)
        assert cached is not None
        assert cached.required_fields['inpatient'][0].field_name == 'patient_id'

    def test_clear_cache(self, sample_rules_yaml):
        """测试清空缓存"""
        parser = RuleParser()
        parser.load_rules(sample_rules_yaml)
        assert parser.get_cached_rules(sample_rules_yaml) is not None

        parser.clear_cache()
        assert parser.get_cached_rules(sample_rules_yaml) is None

    def test_parse_required_fields_groups(self, sample_rules_yaml):
        """测试多分组必填项解析"""
        parser = RuleParser()
        rules = parser.load_rules(sample_rules_yaml)
        assert 'inpatient' in rules.required_fields

    def test_parse_mutual_exclusion_severity(self, sample_rules_yaml):
        """测试互斥规则严重程度解析"""
        parser = RuleParser()
        rules = parser.load_rules(sample_rules_yaml)
        assert rules.mutual_exclusion_rules[0].severity == 'error'

    def test_parse_temporal_sequence_field_pairs(self, sample_rules_yaml):
        """测试时间序规则字段对解析"""
        parser = RuleParser()
        rules = parser.load_rules(sample_rules_yaml)
        ts_rule = rules.temporal_sequence_rules[0]

        assert len(ts_rule.field_pairs) == 1
        pair = ts_rule.field_pairs[0]
        assert pair.earlier == 'admission_time'
        assert pair.later == 'discharge_time'
        assert pair.field_display_earlier == '入院时间'
        assert pair.field_display_later == '出院时间'

    def test_parse_temporal_sequence_single_field(self):
        """测试单字段时间约束规则解析"""
        content = """required_fields: {}
mutual_exclusion_rules: []
temporal_sequence_rules:
  - rule_id: ts003
    name: 体温记录时间约束
    description: 体温记录时间不能超过当前时间
    fields:
      - vital_signs_temperature
    allow_future: false
    severity: warning
    message: "体温记录时间不能超过当前时间"
"""
        f = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8')
        f.write(content)
        f.close()

        try:
            parser = RuleParser()
            rules = parser.load_rules(f.name)
            assert len(rules.temporal_sequence_rules) == 1
            ts_rule = rules.temporal_sequence_rules[0]
            assert ts_rule.fields == ['vital_signs_temperature']
            assert ts_rule.allow_future is False
        finally:
            if os.path.exists(f.name):
                os.unlink(f.name)
