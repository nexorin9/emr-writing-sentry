/**
 * CLI 入口测试
 */
import { execSync } from 'child_process';
import * as path from 'path';

describe('CLI Entry', () => {
  const projectRoot = path.join(__dirname, '..');

  it('should show help with --help flag', () => {
    const result = execSync('node dist/index.js --help', {
      cwd: projectRoot,
      encoding: 'utf-8',
    });
    expect(result).toContain('Usage:');
    expect(result).toContain('analyze');
    expect(result).toContain('report');
  });

  it('should show help with analyze subcommand', () => {
    const result = execSync('node dist/index.js analyze --help', {
      cwd: projectRoot,
      encoding: 'utf-8',
    });
    expect(result).toContain('Usage:');
    expect(result).toContain('analyze');
  });

  it('should show help with report subcommand', () => {
    const result = execSync('node dist/index.js report --help', {
      cwd: projectRoot,
      encoding: 'utf-8',
    });
    expect(result).toContain('Usage:');
    expect(result).toContain('report');
  });

  it('dist/index.js should exist after build', () => {
    const distIndex = path.join(projectRoot, 'dist', 'index.js');
    const fs = require('fs');
    expect(fs.existsSync(distIndex)).toBe(true);
  });
});
