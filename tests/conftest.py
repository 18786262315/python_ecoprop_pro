"""让直接执行 pytest 时能够导入项目根目录模块。"""

import sys
from pathlib import Path


project_root = str(Path(__file__).resolve().parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)
