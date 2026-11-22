# -*- coding: utf-8 -*-
"""全书 999 个头的质量统计（黑边/宽高比/每页密度）。"""
import io
import json
import os
import statistics as st

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

bl, ar, per_page = [], [], {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pages = int(r['page'])
    per_page[pages] = per_page.get(pages, 0) + len(r['heads'])
    for h in r['heads']:
        p = h['file']
        if not os.path.exists(p):
            continue
        w, hh = h['size']
        g = Image.open(p).convert('L').resize((40, 40))
        px = list(g.getdata())
        bl.append(100.0 * sum(1 for v in px if v < 18) / len(px))
        ar.append(max(w, hh) / max(1.0, min(w, hh)))

print('头 %d 个；平均黑 %.1f%%；黑>30%% 的 %d 个；宽高中位 %.2f'
      % (len(bl), st.mean(bl), sum(1 for x in bl if x > 30), st.median(ar)))
print('有头的页 %d；每页中位 %d 个；最多 %d 个'
      % (len([k for k, v in per_page.items() if v]),
         st.median([v for v in per_page.values() if v]),
         max(per_page.values())))
