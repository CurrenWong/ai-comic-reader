# -*- coding: utf-8 -*-
"""解释某页 h# 与 p# 的对应关系：按框版 v2 的画法复现 h 编号，并列出人物框身份来源。"""
import io
import json
import os
import sys

os.chdir(r'D:\Project\AI_comic_reader')
PG = int(sys.argv[1] if len(sys.argv) > 1 else 48)
OUT = 'data/tmp/interp5c'
D = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
HENS = json.load(io.open(os.path.join(OUT, 'head_ens_all.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
pan_rows = {r['page']: r for r in (json.loads(l) for l in
                                   io.open('data/panels.jsonl', encoding='utf-8') if l.strip())}
from PIL import Image


def head_boxes(pg):
    out = []
    for r in rows:
        if r['page'] != pg:
            continue
        pbox = None
        for p in (pan_rows.get(pg, {}).get('panels') or []):
            if str(p.get('id')) == str(r['panel']) and p.get('bbox'):
                pbox = [float(v) for v in p['bbox']]
        im0 = None
        for h in r.get('heads') or []:
            if h.get('dup_of'):
                continue
            bp = h.get('bbox_page')
            if bp:
                gx0, gy0, gw, gh = bp
            elif pbox and h.get('bbox_px'):
                if im0 is None:
                    im0 = Image.open(idx[pg]['file'])
                W0, H0 = im0.size
                pw, ph = pbox[2] / 1000 * W0 * 3, pbox[3] / 1000 * H0 * 3
                b2 = h['bbox_px']
                nx0, ny0 = b2[0] / pw * 1000, b2[1] / ph * 1000
                nx1, ny1 = (b2[0] + b2[2]) / pw * 1000, (b2[1] + b2[3]) / ph * 1000
                gx0 = pbox[0] + nx0 / 1000 * pbox[2]
                gy0 = pbox[1] + ny0 / 1000 * pbox[3]
                gw = (nx1 - nx0) / 1000 * pbox[2]
                gh = (ny1 - ny0) / 1000 * pbox[3]
            else:
                continue
            out.append({'file': h['file'], 'key': r['key'], 'box': [gx0, gy0, gw, gh],
                        'cx': gx0 + gw / 2, 'cy': gy0 + gh / 2, 'desc': h.get('desc'),
                        'tm': h.get('tm_score'), 'truth': ident.get(h['file'])})
    return out


def verdict(h):
    if h['truth']:
        return h['truth'], '真值表'
    r0 = HENS.get(h['file']) or {}
    return (r0.get('char') if r0.get('char') else None), (r0.get('txt') or '?')


hl = sorted(head_boxes(PG), key=lambda h: (h['cy'], h['cx']))
for i, h in enumerate(hl, 1):
    h['tag'] = 'h%d' % i
    nm, why = verdict(h)
    print('%s  %-16s 页面[%.0f,%.0f,%.0f,%.0f] tm=%-6s %s ｜ %s ｜ %s'
          % (h['tag'], os.path.basename(h['file']), h['box'][0], h['box'][1], h['box'][2],
             h['box'][3], h['tm'], nm or '未认出', why, (h['desc'] or '')[:34]))
print()
for m in sorted([x for x in D if x['page'] == PG], key=lambda x: str(x.get('ref'))):
    bb = m.get('bbox')
    inside = [h['tag'] for h in hl if bb and bb[0] <= h['cx'] <= bb[2] and bb[1] <= h['cy'] <= bb[3]]
    hm = m.get('head_match')
    hmt = next((h['tag'] for h in hl if h['file'] == hm), None)
    print('%-4s 人框[%.0f,%.0f,%.0f,%.0f] → 身份 %-6s (%s) ｜ 匹配头框 %s(%s) 距 %s 方式 %s ｜ 落在框内的头: %s'
          % (m.get('ref'), bb[0], bb[1], bb[2], bb[3],
             m.get('head_truth') or m.get('char') or '未认出',
             '头框继承' if m.get('head_truth') else ('裁图判定' if m.get('char') else '无'),
             hmt or os.path.basename(hm or '—'), os.path.basename(hm or ''),
             m.get('head_dist'), m.get('head_how'), ','.join(inside) or '无'))
