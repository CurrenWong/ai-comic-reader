# -*- coding: utf-8 -*-
"""重算 D2 匹配：用修复后的（模板匹配）头框坐标，并解决"C 框裁图判定 vs 框内头判定"冲突。
   写回 data/tmp/interp5c/d_layer.json（旧文件另存 .bak_before_recalc）。
   新增字段：crop_char（裁图判定）/ heads_inside（框内头记号+判定）/ how / conflict
   规则：框内恰好 1 个头 → 采用该头判定（how=inbox1）；多个头 → 取离"框上四分之一中心"最近的
         那个并标 multi（多义，需人工）；无头 → 退回裁图判定（how=crop，标注较弱）。
"""
import io
import json
import os
import shutil
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

import argparse
_ap = argparse.ArgumentParser(description='用模板匹配坐标重算 p↔h 匹配')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--pages', default='48,236,718,875,957')
_A = _ap.parse_args()
OUT = _A.outdir
PAGES = [int(x) for x in _A.pages.split(',') if x.strip()]

D = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
HENS = json.load(io.open(os.path.join(OUT, 'head_ens_all.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
pan_rows = {r['page']: r for r in (json.loads(l) for l in
                                   io.open('data/panels.jsonl', encoding='utf-8') if l.strip())}
from PIL import Image


def verdict(f):
    if ident.get(f):
        return ident[f], '真值表'
    r0 = HENS.get(f) or {}
    return (r0.get('char'), r0.get('txt') or '?')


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
            out.append({'file': h['file'], 'box': [gx0, gy0, gw, gh],
                        'cx': gx0 + gw / 2, 'cy': gy0 + gh / 2, 'desc': h.get('desc')})
    for i, h in enumerate(sorted(out, key=lambda h: (h['cy'], h['cx'])), 1):
        h['tag'] = 'h%d' % i
    return out


HB = {pg: head_boxes(pg) for pg in PAGES}
changed = []
for m in D:
    pg = m['page']
    bb = m.get('bbox')
    if not bb:
        continue
    bx0, by0, bx1, by1 = [float(v) for v in bb]
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    tcx, tcy = cx, by0 + 0.25 * (by1 - by0)
    m['crop_char'] = m.get('char')
    inside = [h for h in HB[pg] if bx0 <= h['cx'] <= bx1 and by0 <= h['cy'] <= by1]
    old = (m.get('head_match'), m.get('head_truth'), m.get('how'))
    m['heads_inside'] = [{'tag': h['tag'], 'file': h['file'],
                          'verdict': verdict(h['file'])[0], 'why': verdict(h['file'])[1]}
                         for h in inside]
    pick, how = None, None
    if inside:
        pick = min(inside, key=lambda h: ((h['cx'] - tcx) ** 2 + (h['cy'] - tcy) ** 2) ** 0.5)
        how = 'inbox1' if len(inside) == 1 else 'inbox-multi'
    else:
        near = min(HB[pg], key=lambda h: ((h['cx'] - cx) ** 2 + (h['cy'] - cy) ** 2) ** 0.5) \
            if HB[pg] else None
        if near and ((near['cx'] - cx) ** 2 + (near['cy'] - cy) ** 2) ** 0.5 <= 90:
            pick, how = near, 'near'
    m['head_match'] = pick['file'] if pick else None
    m['head_dist'] = round(((pick['cx'] - tcx) ** 2 + (pick['cy'] - tcy) ** 2) ** 0.5, 1) \
        if pick else None
    m['head_how'] = how
    hv, hw = (verdict(pick['file']) if pick else (None, None))
    m['head_truth'] = hv
    m['head_ens'] = hw
    m['identity'] = hv or m.get('char')
    m['identity_src'] = ('头框' if hv else ('裁图' if m.get('char') else '无'))
    m['conflict'] = bool(hv and m.get('char') and hv != m['char'])
    m['multi_head'] = bool(len(inside) > 1)
    if (old[0], old[1], old[2]) != (m['head_match'], m['head_truth'], m['head_how']):
        changed.append((pg, m.get('ref'), old[0] and os.path.basename(old[0]), old[1],
                        os.path.basename(m['head_match'] or '—'), m['head_truth'],
                        m['conflict'], len(inside)))
shutil.copy2(os.path.join(OUT, 'd_layer.json'), os.path.join(OUT, 'd_layer.json.bak_before_recalc'))
json.dump(D, io.open(os.path.join(OUT, 'd_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('重算后变化 %d 条（页/人/原匹配头/原身份 → 新匹配头/新身份/冲突/框内头数）：' % len(changed))
for c in changed:
    print('  p%-4d %-4s %s(%s) → %s(%s)  冲突=%s 框内头=%d' % c)
print()
for pg in PAGES:
    conf = [m for m in D if m['page'] == pg and m.get('conflict')]
    multi = [m for m in D if m['page'] == pg and m.get('multi_head')]
    print('p%-4d 冲突 %d 条 %s ｜ 多义(框内多头) %d 条 %s'
          % (pg, len(conf), [(m['ref'], m['crop_char'], m['head_truth']) for m in conf],
             len(multi), [(m['ref'], [h['tag'] for h in m['heads_inside']]) for m in multi]))
