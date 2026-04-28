import * as fs from 'fs';
import * as path from 'path';

export interface Config {
  pythonPath: string;
  reportDir: string;
  rulesDir: string;
  dataDir: string;
}

const DEFAULT_CONFIG: Config = {
  pythonPath: 'python',
  reportDir: './reports',
  rulesDir: './rules',
  dataDir: './data',
};

export class ConfigLoader {
  private config: Config;

  constructor(envPath: string = '.env') {
    this.config = { ...DEFAULT_CONFIG };
    this.loadFromEnv(envPath);
  }

  private loadFromEnv(envPath: string): void {
    if (!fs.existsSync(envPath)) {
      return;
    }

    const content = fs.readFileSync(envPath, 'utf-8');
    const lines = content.split('\n');

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) {
        continue;
      }

      const eqIndex = trimmed.indexOf('=');
      if (eqIndex === -1) {
        continue;
      }

      const key = trimmed.substring(0, eqIndex).trim();
      const value = trimmed.substring(eqIndex + 1).trim();

      if (key === 'PYTHON_PATH') {
        this.config.pythonPath = value;
      } else if (key === 'REPORT_DIR') {
        this.config.reportDir = value;
      } else if (key === 'RULES_DIR') {
        this.config.rulesDir = value;
      } else if (key === 'DATA_DIR') {
        this.config.dataDir = value;
      }
    }
  }

  get<K extends keyof Config>(key: K): Config[K] {
    return this.config[key];
  }

  getAll(): Config {
    return { ...this.config };
  }

  resolvePath(relativePath: string): string {
    if (path.isAbsolute(relativePath)) {
      return relativePath;
    }
    return path.resolve(process.cwd(), relativePath);
  }
}

export const configLoader = new ConfigLoader();
