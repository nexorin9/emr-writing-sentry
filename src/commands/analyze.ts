/**
 * analyze 命令：调用 Python 引擎分析病历文件
 */
import { PythonBridge } from '../python_bridge';
import { Logger } from '../logger';
import { configLoader } from '../config';

export async function runAnalyzeCommand(
  mrFilePath: string,
  rulesFilePath?: string,
  outputFormat: string = 'json'
): Promise<void> {
  const logger = new Logger();
  const config = configLoader.getAll();

  // 使用配置的 python 路径
  const bridge = new PythonBridge(config.pythonPath);

  try {
    logger.info(`开始分析病历文件: ${mrFilePath}`);

    const result = await bridge.runAnalysis(mrFilePath, rulesFilePath);

    if (outputFormat === 'json') {
      console.log(JSON.stringify(result, null, 2));
    } else {
      // 友好格式输出
      console.log('\n========== 病历分析结果 ==========\n');
      console.log(`患者 ID: ${result.patient_id}`);
      console.log(`综合评分: ${result.score} 分\n`);

      if (result.violation_count === 0) {
        console.log('✅ 未发现违规项，病历书写规范！\n');
      } else {
        console.log(`⚠️  发现 ${result.violation_count} 项违规：\n`);

        if (result.missing_fields.length > 0) {
          console.log('【缺失必填项】');
          for (const field of result.missing_fields) {
            const icon = field.severity === 'high' ? '🔴' : field.severity === 'medium' ? '🟡' : '🟢';
            console.log(`  ${icon} ${field.display_name}: ${field.description}`);
          }
          console.log();
        }

        if (result.exclusion_violations.length > 0) {
          console.log('【互斥项违规】');
          for (const v of result.exclusion_violations) {
            const icon = v.severity === 'high' ? '🔴' : v.severity === 'medium' ? '🟡' : '🟢';
            console.log(`  ${icon} ${v.rule_name}: ${v.message}`);
          }
          console.log();
        }

        if (result.temporal_violations.length > 0) {
          console.log('【时间序违规】');
          for (const v of result.temporal_violations) {
            const icon = v.severity === 'high' ? '🔴' : v.severity === 'medium' ? '🟡' : '🟢';
            console.log(`  ${icon} ${v.field_display}: ${v.message}`);
          }
          console.log();
        }
      }
    }

    logger.success(`分析完成`);
  } catch (error) {
    logger.error(`分析失败: ${(error as Error).message}`);
    throw error;
  }
}