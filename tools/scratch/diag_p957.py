# -*- coding: utf-8 -*-
"""诊断 p0957：C 层每个人（含 p9/p10）在 D1′/D2′ 上到底卡在哪一步。"""
import io
import json
import os
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
PG = 957
C = {int(k): v for k, v in json.load(io.open('data/tmp/interp5/c_layer.json',
                                            encoding='utf-8')).items()}
META = [m for m in json.load(io.open('data/tmp/interp5/d_layer.json', encoding='utf-8'))
        if m['page'] == PG]
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
ENS = {}
for l in io.open('data/tmp/id_ens.jsonl', encoding='utf-8'):
    r = json.loads(l)
    ENS[r['file']] = r
pan = next((r for r in (json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8')
                        if l.strip()) if r['page'] == PG), None)
panels = [p for p in (pan or {}).get('panels') or [] if p.get('bbox')]
print('p0957 的格（panels.jsonl）：%s' % [(p.get('id'), [round(v) for v in p['bbox']])
                                        for p in panels])

# 该页权威头框 + 页面坐标 + 集成判定
heads = []
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['page'] != PG:
        continue
    pbox = None
    for p in panels:
        if str(p.get('id')) == str(r['panel']):
            pbox = [float(v) for v in p['bbox']]
    for h in r.get('heads') or []:
        if h.get('bbox_page'):
            gx0, gy0 = float(h['bbox_page'][0]), float(h['bbox_page'][1])
            gx1, gy1 = gx0 + float(h['bbox_page'][2]), gy0 + float(h['bbox_page'][3])
        elif pbox and h.get('bbox'):
            from PIL import Image
            W, H = Image.open(idx[PG]['file']).size
            pw, ph = pbox[2] / 1000 * W * 3, pbox[3] / 1000 * H * 3
            b = h['bbox']
            nx0, ny0, nx1, ny1 = (b[0] / pw * 1000, b[1] / ph * 1000,
                                  (b[0] + b[2]) / pw * 1000, (b[1] + b[3]) / ph * 1000)
            gx0 = pbox[0] + nx0 / 1000 * pbox[2]
            gy0 = pbox[1] + ny0 / 1000 * pbox[3]
            gx1 = pbox[0] + nx1 / 1000 * pbox[2]
            gy1 = pbox[1] + ny1 / 1000 * pbox[3]
        else:
            continue
        e = ENS.get(h['file'], {})
        heads.append({'file': os.path.basename(h['file']), 'panel': r['panel'],
                      'cx': round((gx0 + gx1) / 2), 'cy': round((gy0 + gy1) / 2),
                      'path': h['file'],
                      'ens': '%s %s %.2f' % (e.get('best'), e.get('decision'),
                                             e.get('score') or 0),
                      'truth': ident.get(h['file'])})
print('\n=== 该页权威头框 %d 个 ===' % len(heads))
print('  %-16s %-5s %-14s %-26s %s' % ('头图', '格', '页面中心', '集成判定(best/decision/z)', '真值'))
for h in heads:
    print('  %-16s %-5s (%-4d,%-4d)  %-26s %s'
          % (h['file'], h['panel'], h['cx'], h['cy'], h['ens'], h.get('truth') or '—'))

byref = {m.get('ref'): m for m in META}
print('\n=== C 层 %d 人 ===' % len(C[PG].get('people') or []))
for p in C[PG].get('people') or []:
    r = p.get('ref')
    m = byref.get(r) or {}
    bb = p.get('bbox') or []
    cx = (bb[0] + bb[2]) / 2 if len(bb) == 4 else None
    cy = (bb[1] + bb[3]) / 2 if len(bb) == 4 else None
    inside = [q.get('id') for q in panels if cx is not None
              and q['bbox'][0] <= cx <= q['bbox'][0] + q['bbox'][2]
              and q['bbox'][1] <= cy <= q['bbox'][1] + q['bbox'][3]]
    # 最近头
    near, nd = None, 9e9
    for h in heads:
        if cx is None:
            break
        d = ((h['cx'] - cx) ** 2 + (h['cy'] - cy) ** 2) ** 0.5
        if d < nd:
            near, nd = h, d
    print('  %-4s bbox=%-26s 中心=(%s,%s) 落在格 %-6s ｜ D1′ %-24s ｜ 最近头 %s d=%s'
          % (r, str([round(v) for v in bb]), cx, cy, str(inside) if inside else '（不在格内!）',
             ('%s %.2f' % (m.get('char') or '（未过门限）', m.get('score') or 0)),
             (near['file'] if near else '—'), (round(nd) if near else '—')))
    if r in ('p9', 'p10'):
        print('      → z 排名：%s' % json.dumps(m.get('z_all') or {}, ensure_ascii=False))
        print('      → 集成原始 best=%s score=%s ｜ D2′ 匹配=%s d=%s 身份=%s'
              % (m.get('best'), m.get('score'), (m.get('head_match') or '—').split('/')[-1],
                 m.get('head_dist'), m.get('head_truth') or '—'))
