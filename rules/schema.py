"""质控规则数据结构的 Pydantic 模型定义"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class RequiredFieldRule(BaseModel):
    """必填项规则"""
    field_name: str = Field(..., description="字段名称")
    display_name: str = Field(..., description="显示名称")
    description: str = Field(..., description="字段描述")
    severity: Literal["error", "warning"] = Field(..., description="严重程度")


class RequiredFieldsGroup(BaseModel):
    """必填项分组（如 inpatient、admission_record 等）"""
    group_name: str = Field(..., description="分组名称")
    fields: List[RequiredFieldRule] = Field(default_factory=list, description="该分组下的必填字段")


class FieldPair(BaseModel):
    """时间序规则中的字段对"""
    earlier: str = Field(..., description="较早字段名")
    later: str = Field(..., description="较晚字段名")
    field_display_earlier: Optional[str] = Field(None, description="较早字段显示名")
    field_display_later: Optional[str] = Field(None, description="较晚字段显示名")


class MutualExclusionRule(BaseModel):
    """互斥项规则"""
    rule_id: str = Field(..., description="规则ID")
    name: str = Field(..., description="规则名称")
    description: str = Field(..., description="规则描述")
    fields: List[str] = Field(..., description="互斥字段列表")
    severity: Literal["error", "warning"] = Field(..., description="严重程度")
    message: str = Field(..., description="违规提示信息")


class TemporalSequenceRule(BaseModel):
    """时间序规则"""
    rule_id: str = Field(..., description="规则ID")
    name: str = Field(..., description="规则名称")
    description: str = Field(..., description="规则描述")
    field_pairs: Optional[List[FieldPair]] = Field(default=None, description="字段对列表（earlier/later）")
    fields: Optional[List[str]] = Field(default=None, description="单字段时间约束")
    allow_future: bool = Field(True, description="是否允许未来时间")
    severity: Literal["error", "warning"] = Field(..., description="严重程度")
    message: str = Field(..., description="违规提示信息")


class ClinicalNoteRules(BaseModel):
    """完整质控规则结构"""
    required_fields: dict = Field(..., description="必填项规则字典，按分组组织")
    mutual_exclusion_rules: List[MutualExclusionRule] = Field(default_factory=list, description="互斥项规则列表")
    temporal_sequence_rules: List[TemporalSequenceRule] = Field(default_factory=list, description="时间序规则列表")
