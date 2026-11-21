# -*- coding: utf-8 -*-
"""生成「人工点名表」：把同一角色的多张裁图并排，等你填名字。

输入 data/chars.crops.jsonl（S2b 产物）
输出 chars/name_sheet.jpg + data/chars/pending_clusters.json
"""
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from s5_cluster import attrs, sim  # noqa: E402

CROPS = os.path.join(ROOT, 'data', 'chars.crops.jsonl')
OUT_IMG = os.path.join(ROOT, 'chars', 'name_sheet.jpg')
OUT_JSON = os.path.join(ROOT, 'data', 'chars', 'pending_clusters.json')
THR = 0.5
SAMPLES = 4


def main():
    rows = [json.loads(l) for l in open(CROPS, encoding='utf-8')]
    rows = [r for r in rows if r.get('appearance') and os.path.exists(os.path.join(ROOT, r['crop']))]
    print('裁图', len(rows))

    cls = []
    for r in rows:
        a = attrs(r['appearance'])
        best, bs = None, 0.0
        for c in cls:
            s = sim(a, c['attrs'])
            if s > bs:
                best, bs = c, s
        if best is not None and bs >= THR:
            best['items'].append(r)
            best['attrs'] |= a
        else:
            cls.append({'attrs': set(a), 'items': [r]})
    # 只保留出现 >=2 次的簇，按页数排序
    cls = [c for c in cls if len({i['page'] for i in c['items']}) >= 2]
    cls.sort(key=lambda c: -len({i['page'] for i in c['items']}))
    print('候选人物簇', len(cls))

    cols = SAMPLES
    cell_w, cell_h = 210, 300
    row_h = cell_h + 54
    sheet = Image.new('RGB', (cols * cell_w + 20, max(1, len(cls)) * row_h + 16), (252, 251, 248))
    d = ImageDraw.Draw(sheet)
    out = []
    for ri, c in enumerate(cls):
        pages = sorted({i['page'] for i in c['items']})
        # 每组取面积最大的几张
        items = sorted(c['items'], key=lambda i: -(i['bbox'][2] * i['bbox'][3]))[:SAMPLES]
        y0 = 8 + ri * row_h
        d.text((10, y0 + 4), 'C%02d  p%s  (%d 次)' % (ri + 1, ','.join(map(str, pages[:6])),
                                                     len(c['items'])), fill=(20, 20, 20))
        for ci, it in enumerate(items):
            im = Image.open(os.path.join(ROOT, it['crop'])).convert('RGB')
            im.thumbnail((cell_w - 14, cell_h - 14))
            x = 10 + ci * cell_w
            sheet.paste(im, (x + (cell_w - 14 - im.size[0]) // 2, y0 + 24 + (cell_h - 14 - im.size[1]) // 2))
            d.text((x + 4, y0 + cell_h + 26), 'p%d' % it['page'], fill=(120, 120, 120))
        reps = sorted({i['appearance'] for i in c['items']}, key=len)[:1]
        d.text((10 + cols * cell_w - 180, y0 + 4), (reps[0][:22] if reps else ''), fill=(150, 60, 40))
        out.append({'cluster': 'C%02d' % (ri + 1), 'pages': pages,
                    'n': len(c['items']),
                    'appearance': [i['appearance'] for i in c['items']][:6],
                    'samples': [i['crop'] for i in items],
                    'name': None})

    sheet.save(OUT_IMG, quality=92)
    json.dump(out, open(OUT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('->', OUT_IMG, sheet.size)
    print('->', OUT_JSON)


if __name__ == '__main__':
    sys.exit(main())
