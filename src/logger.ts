type LogLevel = 'info' | 'warn' | 'error' | 'success' | 'debug';

const LEVEL_COLORS: Record<LogLevel, string> = {
  info: '\x1b[36m',    // cyan
  warn: '\x1b[33m',    // yellow
  error: '\x1b[31m',   // red
  success: '\x1b[32m', // green
  debug: '\x1b[90m',   // gray
};

const LEVEL_LABELS: Record<LogLevel, string> = {
  info: 'INFO',
  warn: 'WARN',
  error: 'ERROR',
  success: 'OK',
  debug: 'DEBUG',
};

const RESET = '\x1b[0m';

export class Logger {
  private prefix: string;

  constructor(prefix: string = '') {
    this.prefix = prefix;
  }

  private formatMessage(level: LogLevel, message: string, ...args: unknown[]): string {
    const color = LEVEL_COLORS[level];
    const label = LEVEL_LABELS[level];
    const prefixStr = this.prefix ? `[${this.prefix}] ` : '';
    const argsStr = args.length > 0 ? ' ' + args.map(a => String(a)).join(' ') : '';
    return `${color}[${label}]${RESET} ${prefixStr}${message}${argsStr}`;
  }

  info(message: string, ...args: unknown[]): void {
    console.log(this.formatMessage('info', message, ...args));
  }

  warn(message: string, ...args: unknown[]): void {
    console.warn(this.formatMessage('warn', message, ...args));
  }

  error(message: string, ...args: unknown[]): void {
    console.error(this.formatMessage('error', message, ...args));
  }

  success(message: string, ...args: unknown[]): void {
    console.log(this.formatMessage('success', message, ...args));
  }

  debug(message: string, ...args: unknown[]): void {
    if (process.env.DEBUG) {
      console.log(this.formatMessage('debug', message, ...args));
    }
  }

  withPrefix(prefix: string): Logger {
    return new Logger(prefix);
  }
}

export const logger = new Logger();
