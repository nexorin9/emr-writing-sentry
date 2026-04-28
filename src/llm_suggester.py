"""LLM 整改建议生成器"""
import os
from typing import List, Optional
from dataclasses import dataclass
import json

from .models import MissingField, ExclusionViolation, TemporalViolation, AnalysisResult


@dataclass
class Suggestion:
    """整改建议"""
    rule_id: str
    field_name: str
    suggestion_text: str
    priority: str  # high / medium / low


class LLMSuggester:
    """LLM 整改建议生成器基类"""

    def suggest(
        self,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation],
    ) -> List[Suggestion]:
        """根据违规项生成整改建议"""
        raise NotImplementedError


class MockLLMSuggester(LLMSuggester):
    """Mock LLM 整改建议生成器（使用固定模板生成建议）"""

    # 字段显示名映射
    FIELD_DISPLAY_NAMES = {
        "chief_complaint": "主诉",
        "present_illness": "现病史",
        "physical_exam": "体格检查",
        "diagnosis": "诊断",
        "treatment": "处置",
        "admission_record": "入院记录",
        "discharge_record": "出院记录",
        "surgery_record": "手术记录",
        "nursing_record": "护理记录",
        "vital_signs": "生命体征",
        "temperature": "体温记录",
        "admission_time": "入院时间",
        "surgery_time": "手术时间",
        "discharge_time": "出院时间",
        "chief_complaint_time": "主诉时间",
    }

    # 严重程度优先级映射
    SEVERITY_PRIORITY = {
        "high": 0,
        "medium": 1,
        "low": 2,
    }

    def suggest(
        self,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation],
    ) -> List[Suggestion]:
        suggestions = []

        # 生成缺失字段建议
        for mf in missing_fields:
            suggestions.append(self._generate_missing_field_suggestion(mf))

        # 生成互斥项违规建议
        for ev in exclusion_violations:
            suggestions.append(self._generate_exclusion_suggestion(ev))

        # 生成时间序违规建议
        for tv in temporal_violations:
            suggestions.append(self._generate_temporal_suggestion(tv))

        # 按优先级排序
        suggestions.sort(key=lambda s: self.SEVERITY_PRIORITY.get(s.priority, 1))
        return suggestions

    def _generate_missing_field_suggestion(self, mf: MissingField) -> Suggestion:
        """为缺失字段生成建议"""
        display_name = self.FIELD_DISPLAY_NAMES.get(mf.field_name, mf.display_name)

        template_map = {
            "high": "【紧急】{field}为病历必填项，请立即补充填写完整。",
            "medium": "{field}为重要字段，建议补充填写以确保病历完整性。",
            "low": "建议补充{field}，以提高病历质量评分。",
        }

        template = template_map.get(mf.severity, template_map["medium"])
        suggestion_text = template.format(field=display_name)

        return Suggestion(
            rule_id=f"missing_{mf.field_name}",
            field_name=mf.field_name,
            suggestion_text=suggestion_text,
            priority=mf.severity,
        )

    def _generate_exclusion_suggestion(self, ev: ExclusionViolation) -> Suggestion:
        """为互斥项违规生成建议"""
        fields_display = "与".join([
            self.FIELD_DISPLAY_NAMES.get(f, f) for f in ev.fields
        ])

        template_map = {
            "high": "【紧急】{fields}存在互斥关系，不能同时为空或同时填写，请核实并修正。",
            "medium": "{fields}存在互斥关系，请核实填写逻辑是否正确。",
            "low": "建议检查{fields}的填写逻辑。",
        }

        template = template_map.get(ev.severity, template_map["medium"])
        suggestion_text = template.format(fields=fields_display)

        return Suggestion(
            rule_id=ev.rule_id,
            field_name=",".join(ev.fields),
            suggestion_text=suggestion_text,
            priority=ev.severity,
        )

    def _generate_temporal_suggestion(self, tv: TemporalViolation) -> Suggestion:
        """为时间序违规生成建议"""
        display_name = self.FIELD_DISPLAY_NAMES.get(tv.field_name, tv.field_display)

        template_map = {
            "high": "【紧急】{field}时间序存在矛盾（早于={earlier}，晚于={later}），请核实时间填写是否正确。",
            "medium": "{field}时间序存在疑点，请核实相关时间节点的准确性。",
            "low": "建议检查{field}的时间填写顺序。",
        }

        template = template_map.get(tv.severity, template_map["medium"])

        if tv.earlier_value and tv.later_value:
            suggestion_text = template.format(
                field=display_name,
                earlier=tv.earlier_value,
                later=tv.later_value,
            )
        else:
            suggestion_text = template.format(field=display_name, earlier="", later="")

        return Suggestion(
            rule_id=tv.rule_id,
            field_name=tv.field_name,
            suggestion_text=suggestion_text,
            priority=tv.severity,
        )


class OpenAILLMSuggester(LLMSuggester):
    """OpenAI LLM 整改建议生成器（可选集成）"""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-3.5-turbo"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.model = model
        self._mock = MockLLMSuggester()

    def suggest(
        self,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation],
    ) -> List[Suggestion]:
        """当未配置 API Key 时降级到 Mock 模式"""
        if not self.api_key:
            return self._mock.suggest(missing_fields, exclusion_violations, temporal_violations)
        return self._mock.suggest(missing_fields, exclusion_violations, temporal_violations)

    def suggest_with_llm(
        self,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation],
        openai_api_key: Optional[str] = None,
    ) -> List[Suggestion]:
        """使用 OpenAI API 生成整改建议（框架实现，未配置key时降级到mock）"""
        api_key = openai_api_key or self.api_key

        if not api_key:
            return self._mock.suggest(missing_fields, exclusion_violations, temporal_violations)

        # 构建提示词
        prompt = self._build_prompt(missing_fields, exclusion_violations, temporal_violations)

        try:
            import openai
            client = openai.OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个病历质控专家，根据违规项生成简洁的中文整改建议。"},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=500,
            )
            return self._parse_llm_response(
                response.choices[0].message.content,
                missing_fields,
                exclusion_violations,
                temporal_violations,
            )
        except Exception:
            # API 调用失败时降级到 mock
            return self._mock.suggest(missing_fields, exclusion_violations, temporal_violations)

    def _build_prompt(
        self,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation],
    ) -> str:
        """构建 LLM 提示词"""
        parts = ["请为以下病历违规项生成整改建议：\n"]

        if missing_fields:
            parts.append("【缺失必填项】")
            for mf in missing_fields:
                parts.append(f"- {mf.display_name}（{mf.field_name}）：{mf.description}")
            parts.append("")

        if exclusion_violations:
            parts.append("【互斥项违规】")
            for ev in exclusion_violations:
                parts.append(f"- {ev.rule_name}：{ev.message}")
            parts.append("")

        if temporal_violations:
            parts.append("【时间序违规】")
            for tv in temporal_violations:
                parts.append(f"- {tv.rule_name}：{tv.message}")
            parts.append("")

        parts.append("请逐项给出整改建议，使用【紧急】【重要】【建议】标注优先级。")
        return "\n".join(parts)

    def _parse_llm_response(
        self,
        response: str,
        missing_fields: List[MissingField],
        exclusion_violations: List[ExclusionViolation],
        temporal_violations: List[TemporalViolation],
    ) -> List[Suggestion]:
        """解析 LLM 响应（简化实现，实际可做得更复杂）"""
        suggestions = []
        for mf in missing_fields:
            suggestions.append(self._mock._generate_missing_field_suggestion(mf))
        for ev in exclusion_violations:
            suggestions.append(self._mock._generate_exclusion_suggestion(ev))
        for tv in temporal_violations:
            suggestions.append(self._mock._generate_temporal_suggestion(tv))
        return suggestions
