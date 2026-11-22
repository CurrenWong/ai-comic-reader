# -*- coding: utf-8 -*-
"""三代对比：旧 / v1(仅修裁图) / v2(改提示词+打标)。"""
import io
import json
import os
import statistics as st

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

SETS = [('旧', 'data/heads.jsonl'), ('v1', 'data/tmp/heads_new.jsonl'),
        ('v2', 'data/tmp/heads_v2.jsonl')]


def black(p):
    g = Image.open(p).convert('L').resize((40, 40))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / len(px)


stat = {}
for tag, path in SETS:
    heads, bl, ar, kinds = [], [], [], []
    for line in io.open(path, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            f = h['file']
            if not os.path.exists(f):
                continue
            w, hh = h['size']
            heads.append(f)
            bl.append(black(f))
            ar.append(max(w, hh) / max(1.0, min(w, hh)))
            kinds.append(h.get('kind', 'head'))
    stat[tag] = (len(heads), st.mean(bl) if bl else 0,
                 st.median(ar) if ar else 0,
                 sum(1 for k in kinds if k == 'head'))

print('%-4s %6s %8s %8s %8s' % ('版本', '头数', '平均黑%', '宽高中位', '判为头'))
for tag in ('旧', 'v1', 'v2'):
    n, b, a, k = stat[tag]
    print('%-4s %6d %8.1f %8.2f %8d' % (tag, n, b, a, k))

# 拼图：v1 vs v2，同一个格
v1 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_new.jsonl', encoding='utf-8')}
v2 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v2.jsonl', encoding='utf-8')}
keys = [k for k in v2 if len(v2[k]['heads']) >= 2][:3]
CW, CH = 120, 160
W = CW * 6
H = (CH + 24) * len(keys) * 2
sheet = Image.new('RGB', (W, H), (250, 250, 250))
y = 0
for k in keys:
    for tag, src in (('v1', v1), ('v2', v2)):
        for i, h in enumerate(src[k]['heads'][:6]):
            p = h['file']
            if not os.path.exists(p):
                continue
            t = Image.open(p).convert('RGB')
            t.thumbnail((CW - 6, CH - 6))
            sheet.paste(t, (i * CW + 3, y + 20))
        y += CH + 24
sheet.save('data/tmp/heads_v1_v2.jpg', quality=91)
print('-> data/tmp/heads_v1_v2.jpg（每格：上 v1，下 v2）')
