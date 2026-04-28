/**
 * PythonBridge 桥接层测试
 */
import { PythonBridge } from '../src/python_bridge';
import * as path from 'path';

describe('PythonBridge', () => {
  const bridge = new PythonBridge('python');
  const sampleMrPath = path.join(__dirname, '..', 'data', 'sample_mr_complex.yaml');

  it('should run analysis and return AnalysisResult', async () => {
    const result = await bridge.runAnalysis(sampleMrPath);

    expect(result).toBeDefined();
    expect(result.patient_id).toBeDefined();
    expect(typeof result.violation_count).toBe('number');
    expect(typeof result.score).toBe('number');
    expect(Array.isArray(result.missing_fields)).toBe(true);
    expect(Array.isArray(result.exclusion_violations)).toBe(true);
    expect(Array.isArray(result.temporal_violations)).toBe(true);
  });

  it('should have correct missing_fields structure', async () => {
    const result = await bridge.runAnalysis(sampleMrPath);

    if (result.missing_fields.length > 0) {
      const field = result.missing_fields[0];
      expect(field).toHaveProperty('field_name');
      expect(field).toHaveProperty('display_name');
      expect(field).toHaveProperty('description');
      expect(field).toHaveProperty('severity');
    }
  });

  it('should have correct exclusion_violations structure', async () => {
    const result = await bridge.runAnalysis(sampleMrPath);

    if (result.exclusion_violations.length > 0) {
      const violation = result.exclusion_violations[0];
      expect(violation).toHaveProperty('rule_id');
      expect(violation).toHaveProperty('rule_name');
      expect(violation).toHaveProperty('fields');
      expect(violation).toHaveProperty('message');
      expect(violation).toHaveProperty('severity');
    }
  });

  it('should have correct temporal_violations structure', async () => {
    const result = await bridge.runAnalysis(sampleMrPath);

    if (result.temporal_violations.length > 0) {
      const violation = result.temporal_violations[0];
      expect(violation).toHaveProperty('rule_id');
      expect(violation).toHaveProperty('rule_name');
      expect(violation).toHaveProperty('field_name');
      expect(violation).toHaveProperty('field_display');
      expect(violation).toHaveProperty('message');
      expect(violation).toHaveProperty('severity');
    }
  });

  it('should run report generation', async () => {
    const outputPath = path.join(__dirname, '..', 'test_report_output.html');
    const result = await bridge.runReport(sampleMrPath, outputPath);

    expect(result).toBeDefined();
    expect(result.output_path).toBeDefined();
  });
});
