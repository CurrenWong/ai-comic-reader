# -*- coding: utf-8 -*-
"""再收紧蓝发判定：需 b-r>=10 且 b>=g 且 饱和度>=0.15（排除黑发/灰发）。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\auto_label.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("    blue = (med[2] - med[0]) >= 8 and sat >= 0.12",
              "    blue = (med[2] - med[0]) >= 10 and med[2] >= med[1] and sat >= 0.15")

io.open(P, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('ok')
