# -*- coding: utf-8 -*-
"""一次性迁移：把 panels.jsonl 的格框/气泡框统一成 0-1000 归一化。

· 格框：模型给的是「页面 ×3」像素 → ÷(3·W/1000)
· 气泡框：step02 已除 2，是「页面 1×」像素 → ÷(W/1000)

幂等：每条记录加 coord 字段，已迁移的跳过。
"""
import io
import json
import os
import shutil
import sys
import time

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import coords

P = 'data/panels.jsonl'
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

rows = []
n_pan = n_bub = 0
for line in io.open(P, encoding='utf-8'):
    r = json.loads(line)
    if r.get('coord') == '1000':
        rows.append(r)
        continue
    e = idx.get(int(r['page']))
    if not e:
        rows.append(r)
        continue
    W, H = e['size']

    for pn in r.get('panels', []):
        b = pn.get('bbox')
        if b:
            pn['bbox'] = coords.px_to_1000(b, W, H, 3.0)
            pn['bbox_src'] = 'px_x3'
            n_pan += 1
        for bub in pn.get('bubbles', []) or []:
            bb = bub.get('box')
            if bb:
                bub['box'] = coords.px_to_1000(bb, W, H, 1.0)
                n_bub += 1
    for bub in r.get('orphan_bubbles', []) or []:
        bb = bub.get('box')
        if bb:
            bub['box'] = coords.px_to_1000(bb, W, H, 1.0)
            n_bub += 1
    r['coord'] = '1000'
    rows.append(r)

bak = P + '.bak-' + time.strftime('%Y%m%d-%H%M%S')
shutil.copy2(P, bak)
with io.open(P, 'w', encoding='utf-8') as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + '\n')

print('迁移 %d 格、%d 气泡；备份 %s' % (n_pan, n_bub, bak))

# 抽查：迁移后的格框乘回页面尺寸应落在页内
bad = 0
for r in rows[:200]:
    e = idx.get(int(r['page']))
    if not e:
        continue
    W, H = e['size']
    for pn in r.get('panels', []):
        b = pn.get('bbox') or []
        if len(b) == 4 and (b[0] + b[2] > 1005 or b[1] + b[3] > 1005):
            bad += 1
print('抽查 200 页，越界格 %d 个' % bad)
