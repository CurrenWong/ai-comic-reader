# -*- coding: utf-8 -*-
"""v3（按四角点）对比 v2：数量、黑边、宽高比、可视拼图。"""
import io
import json
import os
import statistics as st

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')


def black(p):
    g = Image.open(p).convert('L').resize((40, 40))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / len(px)


for tag, path in (('v2', 'data/tmp/heads_v2.jsonl'), ('v3', 'data/tmp/heads_v3.jsonl')):
    n, bl, ar = 0, [], []
    for line in io.open(path, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            p = h['file']
            if not os.path.exists(p):
                continue
            w, hh = h['size']
            n += 1
            bl.append(black(p))
            ar.append(max(w, hh) / max(1.0, min(w, hh)))
    print('%s：%d 头，平均黑 %.1f%%，宽高中位 %.2f' % (tag, n, st.mean(bl), st.median(ar)))

v2 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v2.jsonl', encoding='utf-8')}
v3 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v3.jsonl', encoding='utf-8')}
keys = [k for k in v3 if len(v3[k]['heads']) >= 2][:3]
CW, CH = 130, 170
sheet = Image.new('RGB', (CW * 5, CH * len(keys) * 2), (250, 250, 250))
y = 0
for k in keys:
    for src in (v2, v3):
        for i, h in enumerate(src[k]['heads'][:5]):
            p = h['file']
            if not os.path.exists(p):
                continue
            t = Image.open(p).convert('RGB')
            t.thumbnail((CW - 6, CH - 6))
            sheet.paste(t, (i * CW + 3, y + 3))
        y += CH
sheet.save('data/tmp/heads_v2_v3.jpg', quality=91)
print('-> data/tmp/heads_v2_v3.jpg（每格：上 v2，下 v3）')
