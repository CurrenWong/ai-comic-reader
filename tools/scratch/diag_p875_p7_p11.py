# -*- coding: utf-8 -*-
"""诊断 p0875：C 层人物 p7/p11 现在是怎么被（没被）识别的。
打印：① C 层 12 人 + D1/D2 结果 ② 该页权威头框及身份 ③ p7/p11 匹配到的头 → 五角色相似度全表
"""
import io
import json
import os
from collections import defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
PG = 875
TAU = 0.90
C = {int(k): v for k, v in json.load(io.open('data/tmp/interp5/c_layer.json',
                                            encoding='utf-8')).items()}
META = [m for m in json.load(io.open('data/tmp/interp5/d_layer.json', encoding='utf-8'))
        if m['page'] == PG]
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CHARS = sorted({str(p) for p in T['person']})
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
IDX = {c: np.array([hidx[f] for f in hf if ident.get(f) == c]) for c in CHARS}
HID = {}
for l in io.open('data/tmp/heads_v4_identity.jsonl', encoding='utf-8'):
    r0 = json.loads(l)
    HID[r0['file']] = (r0.get('char'), r0.get('score'), r0.get('decision'))

print('=== ① C 层 %d 人 + D1/D2 判定 ===' % len(C[PG].get('people') or []))
byref = {m.get('ref'): m for m in META}
for p in C[PG].get('people') or []:
    r = p.get('ref')
    m = byref.get(r) or {}
    d1 = '%s(%.3f)' % (m.get('char'), m.get('score') or 0) if m.get('char') else \
        '未链接(最高 %s %.3f)' % (m.get('best'), m.get('score') or 0)
    d2 = ('匹配 %s d=%.0f → %s' % (os.path.basename(m.get('head_match') or ''),
                                  m.get('head_dist') or -1,
                                  m.get('head_truth') or '头未命名')
          if m.get('head_match') else '未匹配到头框')
    print('  %-4s bbox=%-28s %-14s ｜ D1 %-28s ｜ D2 %s'
          % (r, str([round(v) for v in (p.get('bbox') or [])]), (p.get('action') or '')[:12],
             d1, d2))

print('\n=== ② 该页权威头框（heads_v4）===')
hrows = []
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['page'] != PG:
        continue
    for h in r['heads']:
        f = h['file']
        hrows.append((f, r['panel'], h.get('desc'), ident.get(f),
                      HID.get(f, (None, None, None))))
for f, pn, desc, tr, hid in hrows:
    print('  %-30s 格%-3s 真值=%-4s step06b=%-14s %s'
          % (os.path.basename(f), pn, tr or '—',
             ('%s %.3f %s' % hid) if hid[0] else '—', (desc or '')[:26]))

print('\n=== ③ 被指认的两张头：五角色相似度全表（类锚点 top3 均值）===')
claims = {'p11': '玄离', 'p7': '清凝'}
for ref, claim in claims.items():
    m = byref.get(ref) or {}
    f = m.get('head_match')
    print('\n  【%s】你说是「%s」；本例匹配到的头 = %s（距离 %.0f）'
          % (ref, claim, os.path.basename(f) if f else '（没匹配到）',
             m.get('head_dist') or -1))
    if not f:
        continue
    i = hidx.get(f)
    if i is None:
        print('    （该头不在嵌入缓存里）')
        continue
    rows = []
    for c in CHARS:
        V = H[IDX[c]] @ H[i]
        top3 = float(np.sort(V)[-3:].mean())
        rows.append((c, top3, float(V.max())))
    rows.sort(key=lambda x: -x[1])
    for c, top3, mx in rows:
        print('    %-4s top3均值 %.4f ｜ 最像单锚点 %.4f ｜ %s'
              % (c, top3, mx, '★ 过 τ=0.90' if top3 >= TAU else
                 ('差 %.4f' % (TAU - top3))))
    rank = next(k for k, r in enumerate(rows, 1) if r[0] == claim)
    print('    你指认的「%s」在五角色里排第 %d（top3 均值 %.4f）→ 需要 τ=%.3f 才能判出'
          % (claim, rank, next(r[1] for r in rows if r[0] == claim),
             next(r[1] for r in rows if r[0] == claim)))
