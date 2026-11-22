# -*- coding: utf-8 -*-
"""审计坐标越界：panels 的 bbox 与 heads 的 bbox_in_panel 各有多少超范围。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

bad_p = ok_p = 0
max_y = 0
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r.get('panels', []):
        b = pn.get('bbox')
        if not b:
            continue
        x, y, w, h = b
        if x + w > 1000 or y + h > 1000:
            bad_p += 1
            max_y = max(max_y, y + h)
        else:
            ok_p += 1
print('panels：正常 %d，越界 %d（最大 y+h=%d）' % (ok_p, bad_p, max_y))

bad_h = ok_h = 0
max_h = 0
for line in io.open('data/heads.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for hd in r.get('heads', []):
        b = hd.get('bbox_in_panel') or []
        if len(b) != 4:
            continue
        if b[0] + b[2] > 1000 or b[1] + b[3] > 1000:
            bad_h += 1
            max_h = max(max_h, b[1] + b[3])
        else:
            ok_h += 1
print('heads ：正常 %d，越界 %d（最大 y+h=%d）' % (ok_h, bad_h, max_h))
