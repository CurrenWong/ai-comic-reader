# -*- coding: utf-8 -*-
"""把某页的 h（头框）与 p（人物框）身份链路逐条摊开：谁依据谁、证据强度各是多少。"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
PG = int(sys.argv[1] if len(sys.argv) > 1 else 957)
OUT = 'data/tmp/interp5c'
D = [m for m in json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
     if m['page'] == PG]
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
                        'cx': gx0 + gw / 2, 'cy': gy0 + gh / 2, 'desc': h.get('desc')})
    for i, h in enumerate(sorted(out, key=lambda h: (h['cy'], h['cx'])), 1):
        h['tag'] = 'h%d' % i
    return out


HB = head_boxes(PG)
print('=== %d 的头框 h#（身份依据 1：精确切图 + 类锚点集成）===' % PG)
for h in HB:
    r0 = HENS.get(h['file']) or {}
    v = ident.get(h['file']) or r0.get('char') or '未认出'
    print(' %-3s %-16s 页面[%.0f,%.0f,%.0f,%.0f]  判定=%-8s %s  ｜ %s'
          % (h['tag'], os.path.basename(h['file']), h['box'][0], h['box'][1], h['box'][2],
             h['box'][3], v, ('真值表' if ident.get(h['file']) else (r0.get('txt') or '?')),
             (h['desc'] or '')[:30]))
print('\n=== %d 的人物框 p#（身份依据 2：C 层 VLM 数人，框粗）===' % PG)
for m in sorted(D, key=lambda x: int(str(x.get('ref', 'p0'))[1:] or 0)):
    inside = [h['tag'] for h in HB if h['box'][0] <= h['cx'] <= m['bbox'][0] + 0 and False]
    inside = [h['tag'] for h in HB
              if m['bbox'][0] <= h['cx'] <= m['bbox'][2] and m['bbox'][1] <= h['cy'] <= m['bbox'][3]]
    print(' %-4s 框[%4.0f,%4.0f,%4.0f,%4.0f]  最终身份=%-6s 来源=%-6s ｜ 框内头=%s ｜ 匹配=%s(%s)'
          % (m.get('ref'), m['bbox'][0], m['bbox'][1], m['bbox'][2], m['bbox'][3],
             m.get('identity') or '未认出', m.get('identity_src') or '无',
             ','.join(inside) or '无',
             os.path.basename(m.get('head_match') or '—'), m.get('head_how') or '—'))
    print('      ① 头框路径：head_truth=%s ｜ ② 裁图路径 crop_char=%s (best=%s z=%s) ｜ 冲突=%s'
          % (m.get('head_truth') or '无', m.get('crop_char') or '无', m.get('best'),
             m.get('score'), m.get('conflict')))
