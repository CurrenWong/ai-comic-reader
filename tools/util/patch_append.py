# -*- coding: utf-8 -*-
"""给 heads_yolo_verify 加 --append/--out，便于分批跑全书。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\heads_yolo_verify.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("    ap.add_argument('--scale', type=int, default=3)",
              "    ap.add_argument('--scale', type=int, default=3)\n"
              "    ap.add_argument('--append', action='store_true')\n"
              "    ap.add_argument('--out', default=REC)")

s = s.replace("    with io.open(REC, 'w', encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:",
              "    mode = 'a' if a.append else 'w'\n"
              "    with io.open(a.out, mode, encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:")

io.open(P, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('ok：--append / --out 已加')
