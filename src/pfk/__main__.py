"""允许 `python -m pfk` 直接运行命令。"""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
