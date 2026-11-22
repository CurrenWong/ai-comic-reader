# -*- coding: utf-8 -*-
"""前/后对比（只挑高黑边样本，按比例贴合，不拉伸）。"""
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import head_crop


def black(im):
    g = im.convert('L').resize((48, 48))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / float(len(px))


idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r.get('panels', []):
        if 'bbox' in pn:
            panels[(int(r['page']), str(pn.get('id')))] = pn

recs = [json.loads(l) for l in io.open('data/heads.jsonl', encoding='utf-8')]

pairs = []
for rec in recs:
    if int(rec['page']) < 15:
        continue
    pn = panels.get((int(rec['page']), str(rec['panel'])))
    e = idx.get(rec['page'])
    if not pn or not e:
        continue
    for hd in rec['heads']:
        fp = os.path.join(ROOT, hd['file'])
        if not os.path.exists(fp):
            continue
        old = Image.open(fp).convert('RGB')
        if black(old) < 40:
            continue
        new, conv = head_crop.crop_head(e['file'], pn['bbox'], hd['bbox_in_panel'])
        if new is None:
            continue
        pairs.append((old, new, os.path.basename(fp), black(old), black(new)))
        if len(pairs) >= 8:
            break
    if len(pairs) >= 8:
        break

CW, CH = 190, 240
sheet = Image.new('RGB', (CW * len(pairs), CH * 2), (250, 250, 250))
for i, (old, new, fn, b0, b1) in enumerate(pairs):
    for row, im in ((0, old), (1, new)):
        im = im.copy()
        im.thumbnail((CW, CH))
        sheet.paste(im, (i * CW + (CW - im.size[0]) // 2, row * CH + (CH - im.size[1]) // 2))
    print('%-20s 黑 %.0f%% -> %.0f%%' % (fn, b0, b1))
sheet.save('data/tmp/ba2.jpg', quality=93)
print('-> data/tmp/ba2.jpg')
