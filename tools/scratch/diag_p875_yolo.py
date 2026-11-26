# -*- coding: utf-8 -*-
"""诊断 p875：p11（用户说=玄离）所在的格，YOLO 到底有没有检出这个头？
   直接调管线 step06_heads 的 detect_tiled / filter_boxes，逐个候选打印**为什么被过滤**。
"""
import io
import json
import os
import sys

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
from PIL import Image  # noqa: E402
import step06_heads as S  # noqa: E402

PG = 875
C = {int(k): v for k, v in json.load(io.open('data/tmp/interp5/c_layer.json',
                                            encoding='utf-8')).items()}
rows = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
pn_page = next(r for r in rows if r['page'] == PG)
panels = [p for p in pn_page['panels'] if p.get('bbox')]
print('p%04d 的格（panels.jsonl）：%s' % (PG, [(p.get('id'), [round(v) for v in p['bbox']])
                                              for p in panels]))
byref = {p.get('ref'): p for p in C[PG].get('people') or []}

im = Image.open('data/index.json') if False else Image.open(
    next(e['file'] for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']
         if e['page'] == PG))
W, H = im.size
print('页图 %dx%d' % (W, H))
for ref in ('p11', 'p7', 'p9'):
    p = byref.get(ref) or {}
    bb = p.get('bbox')
    if not bb:
        continue
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    hit = [q for q in panels if q['bbox'][0] <= cx <= q['bbox'][0] + q['bbox'][2]
           and q['bbox'][1] <= cy <= q['bbox'][1] + q['bbox'][3]]
    print('\n【%s】bbox=%s 中心=(%.0f,%.0f) → 落在格 %s'
          % (ref, [round(v) for v in bb], cx, cy,
             [q.get('id') for q in hit] or '（不在任何格）'))
    for q in hit:
        x, y, w, h = [float(v) for v in q['bbox']]
        crop = im.crop((int(x / 1000 * W), int(y / 1000 * H), int((x + w) / 1000 * W),
                        int((y + h) / 1000 * H)))
        big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
        bw, bh = big.size
        boxes, scores = S.detect_tiled(big, 0.25)
        print('  格%s 图 %dx%d：YOLO 原始候选 %d 个' % (q.get('id'), bw, bh, len(boxes)))
        # 逐个候选：换算到页归一化 + 判定过滤原因
        rel_cx = (cx - x) / w * 1000 * 3
        rel_cy = (cy - y) / h * 1000 * 3
        for (a, b, c, d), sc in sorted(zip(boxes, scores), key=lambda t: -t[1]):
            ar = max(c, d) / max(1.0, min(c, d))
            area = (c * d) / float(bw * bh)
            reasons = []
            if c < 14 or d < 14:
                reasons.append('太小')
            if ar > 2.2:
                reasons.append('宽高比 %.2f>2.2' % ar)
            if area > 0.5:
                reasons.append('面积 %.2f>0.5' % area)
            ccx, ccy = a + c / 2, b + d / 2
            dist = ((ccx - rel_cx) ** 2 + (ccy - rel_cy) ** 2) ** 0.5
            mark = ' ← 指认点附近(%.0f)' % dist if dist < 200 else ''
            print('     候选 [%4d,%4d,%4d,%4d] sc=%.2f 宽高比%.2f 面积%.2f %s%s'
                  % (a, b, c, d, sc, ar, area,
                     ('过滤:' + '/'.join(reasons)) if reasons else '通过', mark))
        kept = S.filter_boxes(boxes, scores, bw, bh)
        print('  过滤后剩下 %d 个：%s' % (len(kept), [(k[0], k[1], k[2] - k[0], k[3] - k[1],
                                                    round(k[4], 2)) for k in kept]))
