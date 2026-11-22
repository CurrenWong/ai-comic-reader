# -*- coding: utf-8 -*-
"""检验头框格式：是 [x,y,w,h] 还是 [x0,y0,x1,y1]。用宽高比判断。"""
import io
import json
import statistics as st

os_dir = r'D:\Project\AI_comic_reader'

for tag, p in (('旧', os_dir + r'\data\heads.jsonl'),
               ('新', os_dir + r'\data\tmp\heads_new.jsonl')):
    a_wh, a_xy = [], []
    for line in io.open(p, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            bb = h['bbox_in_panel']
            if len(bb) != 4:
                continue
            x, y, w, hh = bb
            if w > 0 and hh > 0:
                a_wh.append(w / hh)
            if bb[2] - bb[0] > 0 and bb[3] - bb[1] > 0:
                a_xy.append((bb[2] - bb[0]) / (bb[3] - bb[1]))
    print('%s：按 [x,y,w,h] 宽高比中位 %.2f；按 [x0,y0,x1,y1] 宽高比中位 %.2f'
          % (tag, st.median(a_wh), st.median(a_xy) if a_xy else -1))
    print('   （人头应接近 0.7–0.9，即高比宽大）')
