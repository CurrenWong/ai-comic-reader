# -*- coding: utf-8 -*-
"""验证：panels 的 bbox 是否等于「页面 ×1.6」的像素坐标。

对每个 panel 算越界比例，比较几种缩放因子的贴合度。
"""
import io
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}


def fit_score(factor):
    """返回 (完全放得下的比例, 平均越界量)。"""
    ok = tot = 0
    over_sum = 0.0
    for line in io.open('data/panels.jsonl', encoding='utf-8'):
        r = json.loads(line)
        e = idx.get(int(r['page']))
        if not e:
            continue
        W, H = e['size']
        if not W:
            continue
        for pn in r.get('panels', []):
            b = pn.get('bbox')
            if not b:
                continue
            x, y, w, h = b
            X, Y = W * factor, H * factor
            ox = max(0.0, (x + w) - X) / max(1.0, w)
            oy = max(0.0, (y + h) - Y) / max(1.0, h)
            tot += 1
            over_sum += ox + oy
            if ox <= 0.02 and oy <= 0.02:
                ok += 1
    return ok / max(1, tot), over_sum / max(1, tot)


for f in (1.0, 1.6, 1.8, 2.0, 2.5, 3.0):
    ok, ov = fit_score(f)
    print('factor %.1f：完全放得下 %.0f%%，平均越界 %.2f' % (f, ok * 100, ov))

print('\n页面尺寸样例：')
for pg in (3, 15, 146):
    e = idx[pg]
    im = Image.open(e['file'])
    print('  p%-4d 索引 %sx%s  实际 %s' % (pg, e.get('w'), e.get('h'), im.size))
