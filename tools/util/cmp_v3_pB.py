# -*- coding: utf-8 -*-
"""B 方案 vs v3：数量、黑边、宽高比、可视对比。"""
import io
import json
import os
import statistics as st

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')


def stats(path):
    n, bl, ar = 0, [], []
    for line in io.open(path, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            p = h['file']
            if not os.path.exists(p):
                continue
            w, hh = h['size']
            g = Image.open(p).convert('L').resize((40, 40))
            px = list(g.getdata())
            n += 1
            bl.append(100.0 * sum(1 for v in px if v < 18) / len(px))
            ar.append(max(w, hh) / max(1.0, min(w, hh)))
    return n, (st.mean(bl) if bl else 0), (st.median(ar) if ar else 0)


for tag, p in (('v3 一步框头', 'data/tmp/heads_v3.jsonl'),
               ('B 框人+几何取头', 'data/tmp/heads_pB.jsonl')):
    n, b, a = stats(p)
    print('%-16s 头数 %2d  平均黑 %.1f%%  宽高中位 %.2f' % (tag, n, b, a))

v3 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v3.jsonl', encoding='utf-8')}
pb = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_pB.jsonl', encoding='utf-8')}
keys = [k for k in pb if len(pb[k]['heads']) >= 2][:3]

font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
f_sm = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
CW, CH, LAB, LEFT = 120, 155, 28, 190
W = LEFT + CW * 6 + 10
H = 60 + (CH + LAB) * len(keys) * 2
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
d.text((10, 8), '切头方案对比：v3 = 模型直接框头 ｜ B = 模型框人 + 几何取上部（头）',
       fill=(20, 20, 20), font=font)
y = 46
for k in keys:
    for label, src, color in (('v3 直接框头', v3, (200, 40, 40)),
                              ('B 框人取头', pb, (20, 130, 60))):
        d.text((8, y + 62), label, fill=color, font=f_sm)
        for i, h in enumerate(src.get(k, {}).get('heads', [])[:6]):
            p = h['file']
            if not os.path.exists(p):
                continue
            t = Image.open(p).convert('RGB')
            t.thumbnail((CW - 6, CH - 6))
            sheet.paste(t, (LEFT + i * CW + 3, y + 3))
        y += CH + LAB
    d.text((8, y + 2), '↑ 格 %s' % k, fill=(130, 130, 130), font=f_sm)
    y += 20
sheet.save('data/tmp/cmp_v3_pB.jpg', quality=92)
print('-> data/tmp/cmp_v3_pB.jpg')
