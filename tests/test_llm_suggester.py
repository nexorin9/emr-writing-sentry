"""LLM 整改建议生成器测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.llm_suggester import (
    MockLLMSuggester,
    OpenAILLMSuggester,
    LLMSuggester,
    Suggestion,
)
from src.models import MissingField, ExclusionViolation, TemporalViolation


class TestMockLLMSuggester:
    """MockLLMSuggester 测试"""

    def setup_method(self):
        self.suggester = MockLLMSuggester()

    def test_suggest_returns_list(self):
        """测试返回建议列表"""
        suggestions = self.suggester.suggest([], [], [])
        assert isinstance(suggestions, list)

    def test_suggest_missing_field_high_priority(self):
        """测试高优先级缺失字段建议"""
        missing = [
            MissingField(
                field_name="chief_complaint",
                display_name="主诉",
                description="患者自述的主要症状",
                severity="high",
                group_name="门诊病历",
            )
        ]
        suggestions = self.suggester.suggest(missing, [], [])

        assert len(suggestions) == 1
        assert suggestions[0].priority == "high"
        assert "主诉" in suggestions[0].suggestion_text
        assert "紧急" in suggestions[0].suggestion_text

    def test_suggest_missing_field_medium_priority(self):
        """测试中等优先级缺失字段建议"""
        missing = [
            MissingField(
                field_name="present_illness",
                display_name="现病史",
                description="本次疾病的详细经过",
                severity="medium",
                group_name="门诊病历",
            )
        ]
        suggestions = self.suggester.suggest(missing, [], [])

        assert len(suggestions) == 1
        assert suggestions[0].priority == "medium"
        assert "现病史" in suggestions[0].suggestion_text

    def test_suggest_missing_field_low_priority(self):
        """测试低优先级缺失字段建议"""
        missing = [
            MissingField(
                field_name="nursing_record",
                display_name="护理记录",
                description="患者护理情况记录",
                severity="low",
                group_name="住院病历",
            )
        ]
        suggestions = self.suggester.suggest(missing, [], [])

        assert len(suggestions) == 1
        assert suggestions[0].priority == "low"

    def test_suggest_exclusion_violation_high(self):
        """测试互斥项违规高优先级建议"""
        exclusion = [
            ExclusionViolation(
                rule_id="excl_001",
                rule_name="入院出院记录互斥",
                fields=["admission_record", "discharge_record"],
                severity="high",
                message="入院记录与出院记录不能同时为空",
            )
        ]
        suggestions = self.suggester.suggest([], exclusion, [])

        assert len(suggestions) == 1
        assert suggestions[0].priority == "high"
        assert "互斥" in suggestions[0].suggestion_text

    def test_suggest_temporal_violation_high(self):
        """测试时间序违规高优先级建议"""
        temporal = [
            TemporalViolation(
                rule_id="temp_001",
                rule_name="入院手术时间顺序",
                field_name="surgery_time",
                field_display="手术时间",
                severity="high",
                message="手术时间早于入院时间",
                earlier_value="2024-01-01 08:00",
                later_value="2024-01-01 06:00",
            )
        ]
        suggestions = self.suggester.suggest([], [], temporal)

        assert len(suggestions) == 1
        assert suggestions[0].priority == "high"
        assert "时间序" in suggestions[0].suggestion_text

    def test_suggest_multiple_violations_sorted_by_priority(self):
        """测试多种违规混合时按优先级排序"""
        missing_high = MissingField(
            field_name="chief_complaint", display_name="主诉",
            description="主诉", severity="high", group_name="门诊"
        )
        missing_low = MissingField(
            field_name="nursing_record", display_name="护理记录",
            description="护理记录", severity="low", group_name="住院"
        )
        exclusion_med = ExclusionViolation(
            rule_id="excl_001", rule_name="互斥规则",
            fields=["field_a", "field_b"], severity="medium", message="互斥"
        )

        suggestions = self.suggester.suggest(
            [missing_low, missing_high],
            [exclusion_med],
            []
        )

        assert len(suggestions) == 3
        # 高优先级在前
        assert suggestions[0].priority == "high"
        assert suggestions[1].priority == "medium"
        assert suggestions[2].priority == "low"

    def test_suggest_empty_violations(self):
        """测试无违规时返回空列表"""
        suggestions = self.suggester.suggest([], [], [])
        assert suggestions == []


class TestOpenAILLMSuggester:
    """OpenAILLMSuggester 测试"""

    def test_init_without_api_key(self):
        """测试未配置 API Key 时初始化成功"""
        suggester = OpenAILLMSuggester()
        assert suggester.api_key is None

    def test_init_with_api_key(self):
        """测试配置 API Key 时初始化成功"""
        suggester = OpenAILLMSuggester(api_key="test-key-123")
        assert suggester.api_key == "test-key-123"

    def test_suggest_fallback_to_mock_when_no_api_key(self):
        """测试未配置 API Key 时降级到 Mock"""
        suggester = OpenAILLMSuggester()
        missing = [
            MissingField(
                field_name="chief_complaint", display_name="主诉",
                description="主诉", severity="high", group_name="门诊"
            )
        ]

        suggestions = suggester.suggest(missing, [], [])

        assert len(suggestions) == 1
        assert suggestions[0].priority == "high"

    def test_suggest_with_llm_no_key_fallback(self):
        """测试 suggest_with_llm 未配置 key 时降级到 mock"""
        suggester = OpenAILLMSuggester()
        missing = [
            MissingField(
                field_name="diagnosis", display_name="诊断",
                description="诊断", severity="medium", group_name="门诊"
            )
        ]

        suggestions = suggester.suggest_with_llm(missing, [], [])

        assert len(suggestions) == 1
        assert "诊断" in suggestions[0].suggestion_text


class TestSuggestion:
    """Suggestion 数据类测试"""

    def test_suggestion_creation(self):
        """测试 Suggestion 对象创建"""
        suggestion = Suggestion(
            rule_id="test_001",
            field_name="chief_complaint",
            suggestion_text="请补充主诉",
            priority="high",
        )
        assert suggestion.rule_id == "test_001"
        assert suggestion.field_name == "chief_complaint"
        assert suggestion.suggestion_text == "请补充主诉"
        assert suggestion.priority == "high"
