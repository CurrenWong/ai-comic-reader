# -*- coding: utf-8 -*-
"""精细对比：选定 4 个格，左为整格参照，右为旧(上)/新(下)头图，放大看。"""
import io
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

old = {json.loads(l)['key']: json.loads(l) for l in io.open('data/heads.jsonl', encoding='utf-8')}
new = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_new.jsonl', encoding='utf-8')}

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

keys = ['15_4', '43_4', '23_3', '19_3']
TH, PAD = 190, 6
blocks = []
for k in keys:
    r, pn = panels[k]
    e = idx[int(r['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    pimg = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                    int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    pimg.thumbnail((320, TH))
    blocks.append((k, pimg, old.get(k, {}).get('heads', []), new.get(k, {}).get('heads', [])))

colw = 340
rowh = TH + 2 * (TH // 2 + 10) + 30
sheet = Image.new('RGB', (colw * len(blocks), rowh), (248, 248, 248))
for i, (k, pimg, oh, nh) in enumerate(blocks):
    x0 = i * colw
    sheet.paste(pimg, (x0 + 6, 26))
    yy = 26 + TH + 8
    for tag, hs in (('旧', oh), ('新', nh)):
        xx = x0 + 6
        for hh in hs[:6]:
            p = hh['file']
            if not os.path.exists(p):
                continue
            t = Image.open(p).convert('RGB')
            t.thumbnail((TH // 2, TH // 2))
            sheet.paste(t, (xx, yy))
            xx += t.size[0] + 4
            if xx > x0 + colw - 40:
                break
        yy += TH // 2 + 10
sheet.save('data/tmp/heads_cmp2.jpg', quality=92)
print('-> data/tmp/heads_cmp2.jpg  列顺序:', keys)
for k, _, oh, nh in blocks:
    print('%s：旧 %d 张 / 新 %d 张' % (k, len(oh), len(nh)))
