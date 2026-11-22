# -*- coding: utf-8 -*-
"""标准像挑选表（带黑边自动裁切）。"""
import sys
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')


def trim_black(im, thr=30, pad=3):
    a = np.asarray(im.convert('L'))
    mask = a > thr
    if mask.sum() < 50:
        return im
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    y0, y1 = max(0, rows[0] - pad), min(a.shape[0], rows[-1] + pad)
    x0, x1 = max(0, cols[0] - pad), min(a.shape[1], cols[-1] + pad)
    if (y1 - y0) < 20 or (x1 - x0) < 20:
        return im
    return im.crop((int(x0), int(y0), int(x1), int(y1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--top', type=int, default=8)
    ap.add_argument('--per', type=int, default=9)
    ap.add_argument('--per-sheet', type=int, default=2)
    a = ap.parse_args()

    D = json.load(open(GRAPH, encoding='utf-8'))
    persons = D['persons'][:a.top]
    try:
        f3 = ImageFont.truetype('msyh.ttc', 21)
        f2 = ImageFont.truetype('msyh.ttc', 14)
    except Exception:
        f3 = f2 = None

    CW, IH, LH = 200, 200, 28
    idx = 0
    for start in range(0, len(persons), a.per_sheet):
        chunk = persons[start:start + a.per_sheet]
        idx += 1
        W = a.per * CW + 16
        H = len(chunk) * (IH + LH + 18) + 10
        sheet = Image.new('RGB', (W, H), (252, 251, 248))
        d = ImageDraw.Draw(sheet)
        for ri, p in enumerate(chunk):
            y = 10 + ri * (IH + LH + 18)
            d.text((8, y), '%s ｜ %d章/%d页 ｜ %s' % (p['id'], p['n_chapters'], len(p['pages']),
                                                    (p['rep_desc'] or '')[:30]),
                   fill=(20, 20, 20), font=f3)
            for ci, fp in enumerate(p['members'][:a.per]):
                x = 8 + ci * CW
                tile = Image.new('RGB', (CW - 10, IH), (240, 238, 232))
                full = os.path.join(ROOT, fp)
                if os.path.exists(full):
                    im = trim_black(Image.open(full).convert('RGB'))
                    im.thumbnail((CW - 14, IH - 8))
                    tile.paste(im, ((tile.size[0] - im.size[0]) // 2,
                                    (tile.size[1] - im.size[1]) // 2))
                sheet.paste(tile, (x, y + LH))
                d.rectangle([x, y + LH, x + CW - 10, y + LH + IH], outline=(214, 209, 198))
                d.text((x + 4, y + LH + 3), '%s-%d' % (p['id'], ci + 1),
                       fill=(190, 60, 40), font=f2)
        out = os.path.join(ROOT, 'chars', 'seed_picker_%d.jpg' % idx)
        sheet.save(out, quality=92)
        print('->', out, sheet.size, [p['id'] for p in chunk])


if __name__ == '__main__':
    main()
