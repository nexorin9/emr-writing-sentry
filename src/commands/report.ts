/**
 * report 命令：生成 HTML 报告
 */
import { PythonBridge } from '../python_bridge';
import { Logger } from '../logger';
import { configLoader } from '../config';

export async function runReportCommand(
  mrFilePath: string,
  outputPath: string,
  rulesFilePath?: string
): Promise<void> {
  const logger = new Logger();
  const config = configLoader.getAll();

  const bridge = new PythonBridge(config.pythonPath);

  try {
    logger.info(`开始生成报告: ${mrFilePath}`);

    const result = await bridge.runReport(mrFilePath, outputPath, rulesFilePath);

    logger.success(`报告已生成: ${result.output_path}`);
    console.log(`报告路径: ${result.output_path}`);
  } catch (error) {
    logger.error(`报告生成失败: ${(error as Error).message}`);
    throw error;
  }
}