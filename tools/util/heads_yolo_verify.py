# -*- coding: utf-8 -*-
"""历史入口（提交 0da1d6f 的脚本名），现已并入正式管线 —— 只是薄封装。

真正实现：`tools/pipeline/step06_heads.py`（YOLO 专用检测 + 规则过滤 + VLM 复核）。
保留本文件是为了让旧命令 / 文档里的引用继续可用，**不要在这里改逻辑**。

用法同 step06：
  python tools/util/heads_yolo_verify.py --pages 48,236,718 --workers 4 \
      --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import step06_heads  # noqa: E402

if __name__ == '__main__':
    sys.exit(step06_heads.main())
