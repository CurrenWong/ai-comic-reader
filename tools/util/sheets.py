# -*- coding: utf-8 -*-
"""出两张东西：
1) 待确认人物的多图对照（Q02/Q07/Q09）
2) 已确认人物的代表图集合（每个一张）

用法：python tools/util/sheets.py pending
      python tools/util/sheets.py persons
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
UN = json.load(open(os.path.join(ROOT, 'data', 'user_names.json'), encoding='utf-8'))
HEADS = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'heads.jsonl'), encoding='utf-8')]

try:
    F1 = ImageFont.truetype('msyh.ttc', 26)
    F2 = ImageFont.truetype('msyh.ttc', 17)
except Exception:
    F1 = F2 = None


def trim(im, thr=28, pad=2):
    import numpy as np

    a = np.asarray(im.convert('L'))
    m = a > thr
    if m.sum() < 40:
        return im
    r = np.where(m.any(axis=1))[0]
    c = np.where(m.any(axis=0))[0]
    return im.crop((max(0, int(c[0]) - pad), max(0, int(r[0]) - pad),
                    min(a.shape[1], int(c[-1]) + pad), min(a.shape[0], int(r[-1]) + pad)))


def pending():
    targets = ['Q02', 'Q07', 'Q09']
    CW, CH, LH = 300, 320, 96
    W = 12 + CW * 4
    H = 12 + len(targets) * (CH + LH)
    sheet = Image.new('RGB', (W, H), (252, 251, 248))
    d = ImageDraw.Draw(sheet)
    for gi, pid in enumerate(targets):
        p = by[pid]
        y = 12 + gi * (CH + LH)
        d.text((12, y), '%s ｜ %d 章 / %d 页' % (pid, p['n_chapters'], len(p['pages'])),
               fill=(20, 20, 20), font=F1)
        d.text((12, y + 32), (p['rep_desc'] or '')[:44], fill=(150, 80, 55), font=F2)
        d.text((12, y + 56), '页：%s' % ','.join('p%d' % x for x in p['pages'][:12]),
               fill=(110, 110, 110), font=F2)
        for i, fp in enumerate(p['members'][:4]):
            x = 12 + i * CW
            tile = Image.new('RGB', (CW - 12, CH - 8), (240, 238, 232))
            full = os.path.join(ROOT, fp)
            if os.path.exists(full):
                im = trim(Image.open(full).convert('RGB'))
                im.thumbnail((CW - 20, CH - 20))
                tile.paste(im, ((tile.size[0] - im.size[0]) // 2, (tile.size[1] - im.size[1]) // 2))
            sheet.paste(tile, (x, y + 84))
    out = os.path.join(ROOT, 'chars', 'pending_check.jpg')
    sheet.save(out, quality=93)
    print('->', out, sheet.size)


def gather(name, info):
    files = []
    for pid in info.get('pids') or []:
        files += by[pid]['members']
    for f in ['named_%s.json' % name, 'named_%s_b.json' % name]:
        p = os.path.join(ROOT, 'data', f)
        if os.path.exists(p):
            files += [h['file'] for h in json.load(open(p, encoding='utf-8')).get('hits') or []]
    p = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
    if os.path.exists(p):
        files += [h['file'] for h in json.load(open(p, encoding='utf-8')).get('hits') or []]
    page_of = {}
    for rec in HEADS:
        for h in rec['heads']:
            page_of[h['file']] = rec['page']
    seen, out = set(), []
    for f in files:
        if f in seen or not os.path.exists(os.path.join(ROOT, f)):
            continue
        seen.add(f)
        out.append((page_of.get(f, 0), f))
    out.sort()
    return out[:12]


def persons():
    CW, CH, LH = 200, 230, 54
    names = list(UN.keys())
    per = 2
    for part in range(0, len(names), per):
        chunk = names[part:part + per]
        W = 140 + CW * 6
        H = 12 + len(chunk) * (CH + LH + 10)
        sheet = Image.new('RGB', (W, H), (252, 251, 248))
        d = ImageDraw.Draw(sheet)
        for gi, name in enumerate(chunk):
            info = UN[name]
            y = 12 + gi * (CH + LH + 10)
            d.text((12, y + 6), name, fill=(20, 20, 20), font=F1)
            d.text((12, y + 40), '簇 %s' % (','.join(info.get('pids') or []) or '规则筛出'),
                   fill=(120, 120, 120), font=F2)
            for i, (pg, fp) in enumerate(gather(name, info)):
                x = 140 + i * CW
                tile = Image.new('RGB', (CW - 10, CH - 6), (240, 238, 232))
                im = trim(Image.open(os.path.join(ROOT, fp)).convert('RGB'))
                im.thumbnail((CW - 18, CH - 16))
                tile.paste(im, ((tile.size[0] - im.size[0]) // 2, (tile.size[1] - im.size[1]) // 2))
                sheet.paste(tile, (x, y))
                d.text((x + 2, y + CH - 2), 'p%d' % pg, fill=(90, 90, 90), font=F2)
        out = os.path.join(ROOT, 'chars', 'set_%d.jpg' % (part // per + 1))
        sheet.save(out, quality=93)
        print('->', out, sheet.size, chunk)


if __name__ == '__main__':
    if sys.argv[1] == 'pending':
        pending()
    else:
        persons()
