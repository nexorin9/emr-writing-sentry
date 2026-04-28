/**
 * Python 引擎桥接层：通过 child_process 调用 Python 核心引擎
 */
import { spawn } from 'child_process';
import * as path from 'path';
import { AnalysisResult, ReportResult } from './types';

export class PythonBridge {
  private pythonPath: string;
  private projectRoot: string;

  constructor(pythonPath: string = 'python') {
    this.pythonPath = pythonPath;
    // 项目根目录：emr-writing-sentry/ (parent of src/)
    this.projectRoot = path.join(__dirname, '..');
  }

  /**
   * 运行病历分析，返回分析结果
   */
  async runAnalysis(mrFilePath: string, rulesFilePath?: string): Promise<AnalysisResult> {
    return new Promise((resolve, reject) => {
      const mrAbsPath = path.isAbsolute(mrFilePath) ? mrFilePath : path.join(this.projectRoot, mrFilePath);
      const args = [
        '-m', 'src.cli',
        'analyze',
        mrAbsPath,
        '--output', 'json'
      ];

      if (rulesFilePath) {
        const rulesAbsPath = path.isAbsolute(rulesFilePath) ? rulesFilePath : path.join(this.projectRoot, rulesFilePath);
        args.push('--rules', rulesAbsPath);
      }

      const child = spawn(this.pythonPath, args, {
        cwd: this.projectRoot,
        shell: true,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      let stdout = '';
      let stderr = '';

      child.stdout?.on('data', (data) => {
        stdout += data.toString();
      });

      child.stderr?.on('data', (data) => {
        stderr += data.toString();
      });

      child.on('close', (code) => {
        if (code !== 0) {
          reject(new Error(`Python process exited with code ${code}: ${stderr}`));
          return;
        }

        try {
          const result = JSON.parse(stdout.trim()) as AnalysisResult;
          resolve(result);
        } catch (e) {
          reject(new Error(`Failed to parse JSON output: ${stdout}\nError: ${e}`));
        }
      });

      child.on('error', (err) => {
        reject(new Error(`Failed to spawn Python process: ${err.message}`));
      });
    });
  }

  /**
   * 运行报告生成，返回报告文件路径
   */
  async runReport(mrFilePath: string, outputPath: string, rulesFilePath?: string): Promise<ReportResult> {
    return new Promise((resolve, reject) => {
      const mrAbsPath = path.isAbsolute(mrFilePath) ? mrFilePath : path.join(this.projectRoot, mrFilePath);
      const outputAbsPath = path.isAbsolute(outputPath) ? outputPath : path.join(this.projectRoot, outputPath);
      const args = [
        '-m', 'src.cli',
        'report',
        mrAbsPath,
        '--output', outputAbsPath
      ];

      if (rulesFilePath) {
        const rulesAbsPath = path.isAbsolute(rulesFilePath) ? rulesFilePath : path.join(this.projectRoot, rulesFilePath);
        args.push('--rules', rulesAbsPath);
      }

      const child = spawn(this.pythonPath, args, {
        cwd: this.projectRoot,
        shell: true,
        stdio: ['pipe', 'pipe', 'pipe']
      });

      let stdout = '';
      let stderr = '';

      child.stdout?.on('data', (data) => {
        stdout += data.toString();
      });

      child.stderr?.on('data', (data) => {
        stderr += data.toString();
      });

      child.on('close', (code) => {
        if (code !== 0) {
          reject(new Error(`Python process exited with code ${code}: ${stderr}`));
          return;
        }

        // 从 stdout 中提取报告路径
        const match = stdout.match(/报告已生成:\s*(.+)/);
        const reportPath = match ? match[1].trim() : outputAbsPath;

        resolve({ output_path: reportPath });
      });

      child.on('error', (err) => {
        reject(new Error(`Failed to spawn Python process: ${err.message}`));
      });
    });
  }
}