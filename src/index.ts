#!/usr/bin/env node

import { Command } from 'commander';
import * as dotenv from 'dotenv';
import { runAnalyzeCommand } from './commands/analyze';
import { runReportCommand } from './commands/report';
import { configLoader } from './config';

// Load environment variables
dotenv.config();

const program = new Command();

program
  .name('emr-writing-sentry')
  .description('电子病历书写时实时缺陷标注系统 CLI')
  .version('1.0.0')
  .option('-p, --python-path <path>', 'Python 解释器路径', configLoader.get('pythonPath'));

program
  .command('analyze')
  .description('分析病历文件')
  .argument('<file>', '病历文件路径 (YAML)')
  .option('-r, --rules <file>', '质控规则文件路径', 'rules/clinical_note_rules.yaml')
  .option('-o, --output <type>', '输出格式 (json/text)', 'json')
  .action(async (file, options) => {
    try {
      await runAnalyzeCommand(file, options.rules, options.output);
    } catch (error) {
      console.error('命令执行失败:', (error as Error).message);
      process.exit(1);
    }
  });

program
  .command('report')
  .description('生成 HTML 报告')
  .argument('<file>', '病历文件路径 (YAML)')
  .option('-r, --rules <file>', '质控规则文件路径', 'rules/clinical_note_rules.yaml')
  .option('-o, --output <file>', '输出文件路径', 'report.html')
  .action(async (file, options) => {
    try {
      await runReportCommand(file, options.output, options.rules);
    } catch (error) {
      console.error('命令执行失败:', (error as Error).message);
      process.exit(1);
    }
  });

program.parse();