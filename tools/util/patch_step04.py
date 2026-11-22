# -*- coding: utf-8 -*-
"""step04 跳过没有 vlm 的记录（补页时个别页失败）。"""
import io

P = r'D:\Project\AI_comic_reader\tools\pipeline\step04_bubbles.py'
s = io.open(P, encoding='utf-8').read()

if "if 'vlm' not in v" not in s:
    s = s.replace("        panels = []\n        if v:",
                  "        panels = []\n        if v and 'vlm' in v:")
    io.open(P, 'w', encoding='utf-8').write(s)

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok：已加 vlm 缺失保护')
