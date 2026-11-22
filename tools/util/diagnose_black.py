# -*- coding: utf-8 -*-
"""定位人头裁图黑边来源：页面本身？格子框选错？还是模型框选错？"""
import io
import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)


def black_frac(im, box=None):
    if box:
        im = im.crop(box)
    g = im.convert('L').resize((80, 80))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / len(px)


# 1) 页面本身黑不黑
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
for pg in (146, 23, 33):
    e = idx[pg]
    im = Image.open(e['file']).convert('RGB')
    print('p%-4d %-44s %dx%d  整页纯黑 %.0f%%' % (pg, e['file'], im.size[0], im.size[1],
                                                black_frac(im)))

# 2) 对应格子的框
want = {('146', '5'), ('23', '3'), ('33', '2')}
print('\n格子框与黑占比：')
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if (str(r['page']), str(r.get('id'))) not in want:
        continue
    e = idx[r['page']]
    im = Image.open(e['file']).convert('RGB')
    W, H = im.size
    x, y, w, h = r['bbox']
    box = (int(x / 1000 * W), int(y / 1000 * H),
           int((x + w) / 1000 * W), int((y + h) / 1000 * H))
    print('  p%s 格%s bbox=%s → 像素 %s  格内纯黑 %.0f%%' % (
        r['page'], r.get('id'), r['bbox'], box, black_frac(im, box)))
