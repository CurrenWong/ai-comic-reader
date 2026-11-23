# -*- coding: utf-8 -*-
"""用 CLIP 嵌入做簇内离群检测：离该人「平均长相」越远越可疑。

用途不是认人，而是**剔除张冠李戴**（把皱纹老头留在玄离、把绿色独眼怪留在老君）。
输入：data/tmp/emb_clipvitbasepatch32.npy + 同名 .json（文件顺序）
输出：data/tmp/outliers_emb.json、data/tmp/outliers_emb.jpg
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

emb = np.load('data/tmp/emb_clipvitbasepatch32.npy')
files = json.load(open('data/tmp/emb_clipvitbasepatch32.json', encoding='utf-8'))
idx = {f: i for i, f in enumerate(files)}
desc_of = {}
page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of.setdefault(h['file'], h.get('desc') or '')
        page_of.setdefault(h['file'], int(r['page']))

pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

out = {}
for person, fs in pf.items():
    ids = [idx[f] for f in fs if f in idx]
    if len(ids) < 10:
        continue
    V = emb[ids]
    c = V.mean(axis=0)
    c /= np.linalg.norm(c)
    sims = V @ c
    mu, sd = sims.mean(), sims.std()
    thr = mu - 1.1 * sd
    bad = [(float(sims[k]), fs[k]) for k in range(len(ids)) if sims[k] < thr]
    bad.sort()
    out[person] = [{'file': f, 'sim': round(s, 3),
                     'desc': desc_of.get(f, ''),
                     'page': page_of.get(f)} for s, f in bad]
    print('%-4s %3d 张，中心相似度 %.3f±%.3f，阈值 %.3f → 离群 %d 张'
          % (person, len(ids), mu, sd, thr, len(bad)))

json.dump(out, open('data/tmp/outliers_emb.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 150
rows = []
for person in ('老君', '无限', '玄离', '清凝'):
    for b in out.get(person, [])[:10]:
        rows.append((person, b))
COLS = 8
nr = (len(rows) + COLS - 1) // COLS
sheet = Image.new('RGB', (CELL * COLS, (CELL + 42) * nr), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (person, b) in enumerate(rows):
    x = (i % COLS) * CELL
    y = (i // COLS) * (CELL + 42)
    if os.path.exists(b['file']):
        im = Image.open(b['file']).convert('RGB')
        im.thumbnail((CELL - 8, CELL - 8))
        sheet.paste(im, (x + 4, y + 4))
    d.text((x + 4, y + CELL - 2), '%s p%s' % (person, b['page']),
           fill=(200, 0, 0), font=font)
    d.text((x + 4, y + CELL + 14), '%.2f %s' % (b['sim'], (b['desc'] or '')[:16]),
           fill=(110, 110, 110), font=font)
sheet.save('data/tmp/outliers_emb.jpg', quality=92)
print('-> data/tmp/outliers_emb.jpg（%d 张）' % len(rows))
