# -*- coding: utf-8 -*-
"""给 heads_yolo_verify 加 --conf / --scale 参数。"""
import io
import re

P = r'D:\Project\AI_comic_reader\tools\util\heads_yolo_verify.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("    ap.add_argument('--workers', type=int, default=4)",
              "    ap.add_argument('--workers', type=int, default=4)\n"
              "    ap.add_argument('--conf', type=float, default=0.25)\n"
              "    ap.add_argument('--scale', type=int, default=3)")

s = s.replace("def work(job):\n    row, pn = job",
              "def work(job):\n    row, pn, conf = job")
s = s.replace("    boxes, scores = detect(big)",
              "    boxes, scores = detect(big, conf)")
s = s.replace("    big = panel.resize((panel.size[0] * 3, panel.size[1] * 3), Image.LANCZOS)",
              "    big = panel.resize((panel.size[0] * SCALE[0], panel.size[1] * SCALE[0]),\n"
              "                       Image.LANCZOS)")
s = s.replace("                jobs.append((r, pn))", "                jobs.append((r, pn, a.conf))")

s = s.replace("    print('页 %d–%d，格 %d 个' % (lo, hi, len(jobs)), flush=True)",
              "    SCALE[0] = a.scale\n"
              "    print('页 %d–%d，格 %d 个，conf=%.2f，放大 %d×'\n"
              "          % (lo, hi, len(jobs), a.conf, a.scale), flush=True)")

io.open(P, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched；conf/scale 已支持')
