"""允许通过 python -m src.cli 运行 CLI"""
import sys
from src.cli import main

if __name__ == '__main__':
    sys.exit(main())