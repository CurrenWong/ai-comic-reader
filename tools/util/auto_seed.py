# -*- coding: utf-8 -*-
"""自动挑标准像：每人选一张最清晰正面照，并出确认图。

判据（不用模型，纯图像统计）：
  面积够大、亮度适中、对比度高、接近方形（不是细长条）、脸在画面中间。
输出 data/seeds.json + chars/seed_confirm.jpg
"""
import sys
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
OUT_JSON = os.path.join(ROOT, 'data', 'seeds.json')
OUT_IMG = os.path.join(ROOT, 'chars', 'seed_confirm.jpg')
TOPN = 8


def score(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    g = np.asarray(im.convert('L'), dtype=np.float32)
    mean = float(g.mean())
    std = float(g.std())
    ratio = max(w, h) / max(1, min(w, h))
    s = 0.0
    s += min(w * h, 90000) / 90000 * 2.0          # 面积
    s += min(std, 60) / 60 * 3.0                   # 对比
    if 70 <= mean <= 200:
        s += 1.5
    s -= max(0.0, ratio - 1.5) * 2.0               # 惩罚细长
    if w < 60 or h < 60:
        s -= 2.0
    return s


def trim(im, thr=30, pad=2):
    a = np.asarray(im.convert('L'))
    m = a > thr
    if m.sum() < 50:
        return im
    rows = np.where(m.any(axis=1))[0]
    cols = np.where(m.any(axis=0))[0]
    return im.crop((max(0, int(cols[0]) - pad), max(0, int(rows[0]) - pad),
                    min(a.shape[1], int(cols[-1]) + pad), min(a.shape[0], int(rows[-1]) + pad)))


def main():
    G = json.load(open(GRAPH, encoding='utf-8'))
    persons = G['persons'][:TOPN]
    picks = []
    for p in persons:
        scored = []
        for f in p['members']:
            fp = os.path.join(ROOT, f)
            if os.path.exists(fp):
                scored.append((score(fp), f))
        scored.sort(reverse=True)
        best = scored[0][1] if scored else p['rep']
        picks.append({'id': p['id'], 'seed': best, 'desc': p['rep_desc'], 'score': round(scored[0][0], 2) if scored else -9,
                      'chapters': p['n_chapters'], 'pages': len(p['pages']),
                      'alts': [f for _, f in scored[:4]]})
    json.dump(picks, open(OUT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    try:
        f1 = ImageFont.truetype('msyh.ttc', 19)
        f2 = ImageFont.truetype('msyh.ttc', 14)
    except Exception:
        f1 = f2 = None

    CW, BH, SH = 150, 230, 92
    W = 8 + 8 * (CW + 8)
    H = 8 + BH + 30 + SH + 26 + 26
    sheet = Image.new('RGB', (W, H), (252, 251, 248))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(picks):
        x = 8 + i * (CW + 8)
        big = Image.new('RGB', (CW, BH), (240, 238, 232))
        fp = os.path.join(ROOT, p['seed'])
        if os.path.exists(fp):
            im = trim(Image.open(fp).convert('RGB'))
            im.thumbnail((CW - 8, BH - 8))
            big.paste(im, ((CW - im.size[0]) // 2, (BH - im.size[1]) // 2))
        sheet.paste(big, (x, 8))
        d.rectangle([x, 8, x + CW, 8 + BH], outline=(200, 195, 185))
        d.text((x + 2, 10 + BH), '%s' % p['id'], fill=(190, 60, 40), font=f1)
        d.text((x + 2, 34 + BH), '%d章/%d页' % (p['chapters'], p['pages']), fill=(90, 90, 90), font=f2)
        if p.get('score', 0) < 2.5:
            d.text((x + 2, BH - 16), '建议人工挑', fill=(200, 40, 30), font=f2)
        # 备选小图
        for j, alt in enumerate(p['alts'][:4]):
            ap = os.path.join(ROOT, alt)
            if not os.path.exists(ap):
                continue
            im = trim(Image.open(ap).convert('RGB'))
            im.thumbnail((SH - 8, SH - 8))
            tile = Image.new('RGB', (SH, SH), (240, 238, 232))
            tile.paste(im, ((SH - im.size[0]) // 2, (SH - im.size[1]) // 2))
            sheet.paste(tile, (x, 70 + BH))
            d.text((x + 3, 74 + BH), '%s' % 'ABCD'[j], fill=(150, 150, 150), font=f2)
            break
    d.text((8, H - 22), '大图 = 我自动挑的标准像；下面小图 = 备选。不满意就说「Q01 改 B」这种。',
           fill=(60, 60, 60), font=f2)
    sheet.save(OUT_IMG, quality=92)
    print('->', OUT_IMG, sheet.size)
    for p in picks:
        print('  %s ← %s  score=%.2f%s' % (p['id'], p['seed'], p['score'], '  <-- 建议人工挑' if p['score'] < 2.5 else ''))


if __name__ == '__main__':
    main()
