# -*- coding: utf-8 -*-
"""验收：把通过校验的头框画回格子上，看位置和覆盖面。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

recs = [json.loads(l) for l in io.open('data/tmp/heads_v4.jsonl', encoding='utf-8')]
by_key = {r['key']: r for r in recs}
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

picked = [k for k in by_key if len(by_key[k]['heads']) >= 2][:4]
picked += [k for k in by_key if by_key[k]['n_cand'] == 0][:2]

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CW, CH = 260, 260
sheet = Image.new('RGB', (CW * len(picked), CH + 24), (255, 255, 255))
d0 = ImageDraw.Draw(sheet)
for i, k in enumerate(picked):
    row, pn = panels[k]
    e = idx[int(row['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    sc = 3
    big = panel.resize((panel.size[0] * sc, panel.size[1] * sc), Image.LANCZOS)
    vis = big.resize((CW, CH))
    sx, sy = CW / big.size[0], CH / big.size[1]
    dd = ImageDraw.Draw(vis)
    rec = by_key[k]
    for hd in rec['heads']:
        a, b, c, d = hd['bbox']
        dd.rectangle([a * sx, b * sy, c * sx, d * sy], outline=(0, 190, 0), width=2)
    sheet.paste(vis, (i * CW, 22))
    d0.text((i * CW + 3, 4), '%s  候选%d/通过%d' % (k, rec['n_cand'], len(rec['heads'])),
            fill=(30, 30, 30), font=font)

sheet.save('data/tmp/v4_check.jpg', quality=92)
print('-> data/tmp/v4_check.jpg  格：', picked)

# 统计
n0 = sum(1 for r in recs if r['n_cand'] == 0)
print('80 格中：0 候选 %d 格；候选总数 %d；通过 %d'
      % (n0, sum(r['n_cand'] for r in recs), sum(len(r['heads']) for r in recs)))
