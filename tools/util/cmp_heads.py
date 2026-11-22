# -*- coding: utf-8 -*-
"""对比新旧头框：数量、黑边、可视拼图。"""
import io
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

old = {}
for l in io.open('data/heads.jsonl', encoding='utf-8'):
    r = json.loads(l)
    old[r['key']] = r
new = {}
for l in io.open('data/tmp/heads_new.jsonl', encoding='utf-8'):
    r = json.loads(l)
    new[r['key']] = r


def black(im):
    g = im.convert('L').resize((40, 40))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / len(px)


rows = []
for k in new:
    o = old.get(k)
    nh = new[k]['heads']
    oh = (o or {}).get('heads', [])
    ob = [black(Image.open(h['file'])) for h in oh if os.path.exists(h['file'])]
    nb = [black(Image.open(h['file'])) for h in nh if os.path.exists(h['file'])]
    rows.append((k, len(oh), len(nh),
                 (sum(ob) / len(ob) if ob else -1),
                 (sum(nb) / len(nb) if nb else -1)))

print('%-10s 旧头数 新头数  旧黑%%  新黑%%' % '格')
for k, a, b2, ob, nb in rows:
    print('%-10s   %2d     %2d    %5.1f  %5.1f' % (k, a, b2, ob, nb))

ta = sum(r[1] for r in rows)
tb = sum(r[2] for r in rows)
allob = [x for r in rows if r[3] >= 0 for x in [r[3]]]
allnb = [x for r in rows if r[4] >= 0 for x in [r[4]]]
print('\n合计：旧 %d 头 / 新 %d 头' % (ta, tb))
print('平均黑边：旧 %.1f%% / 新 %.1f%%' % (sum(allob) / len(allob), sum(allnb) / len(allnb)))

# 拼图：每个格 上排=旧，下排=新
CW, CH = 110, 150
cells = []
for k in list(new)[:4]:
    o = old.get(k, {}).get('heads', [])
    n = new[k]['heads']
    m = max(len(o), len(n), 1)
    cells.append((k, o, n, m))

W = CW * max(c[3] for c in cells)
H = CH * 2 * len(cells) + 18 * len(cells)
sheet = Image.new('RGB', (W, H), (250, 250, 250))
y = 0
for k, o, n, m in cells:
    for row, hs in ((0, o), (1, n)):
        for i, h in enumerate(hs):
            p = os.path.join('.', h['file'])
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert('RGB')
            im.thumbnail((CW - 6, CH - 6))
            sheet.paste(im, (i * CW + 3, y + row * CH + 3))
    y += CH * 2 + 18
sheet.save('data/tmp/heads_cmp.jpg', quality=90)
print('-> data/tmp/heads_cmp.jpg（每格：上=旧，下=新）')
