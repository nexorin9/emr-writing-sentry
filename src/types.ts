/**
 * TypeScript 类型定义（与 Python 输出 JSON 对齐）
 */

export interface MissingField {
  field_name: string;
  display_name: string;
  description: string;
  severity: 'high' | 'medium' | 'low';
}

export interface ExclusionViolation {
  rule_id: string;
  rule_name: string;
  fields: string[];
  message: string;
  severity: 'high' | 'medium' | 'low';
}

export interface TemporalViolation {
  rule_id: string;
  rule_name: string;
  field_name: string;
  field_display: string;
  message: string;
  severity: 'high' | 'medium' | 'low';
  earlier_value?: string;
  later_value?: string;
}

export interface ScoreResult {
  total_score: number;
  required_fields_score: number;
  mutual_exclusion_score: number;
  temporal_sequence_score: number;
  missing_fields_count: number;
  exclusion_violations_count: number;
  temporal_violations_count: number;
  max_missing_fields: number;
  max_exclusion_violations: number;
  max_temporal_violations: number;
}

export interface AnalysisResult {
  patient_id: string;
  violation_count: number;
  score: number;
  missing_fields: MissingField[];
  exclusion_violations: ExclusionViolation[];
  temporal_violations: TemporalViolation[];
}

export interface ReportResult {
  output_path: string;
}
