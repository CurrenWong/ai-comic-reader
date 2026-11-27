# -*- coding: utf-8 -*-
"""复现框版上"头框标签"的确切文字（含归属 p#），用于核对。用法：python check_owners.py 875"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
PG = int(sys.argv[1] if len(sys.argv) > 1 else 875)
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
            out.append({'file': h['file'], 'box': [gx0, gy0, gw, gh],
                        'cx': gx0 + gw / 2, 'cy': gy0 + gh / 2})
    for i, h in enumerate(sorted(out, key=lambda h: (h['cy'], h['cx'])), 1):
        h['tag'] = 'h%d' % i
    return out


hl = head_boxes(PG)
for h in hl:
    nm = ident.get(h['file']) or (HENS.get(h['file']) or {}).get('char')
    owners = [m.get('ref') for m in D if m.get('bbox')
              and m['bbox'][0] <= h['cx'] <= m['bbox'][2]
              and m['bbox'][1] <= h['cy'] <= m['bbox'][3]]
    print('  标签文字： "%s %s →%s"   （头图 %s  页面[%.0f,%.0f,%.0f,%.0f]）'
          % (h['tag'], nm or '未认出', '/'.join(owners) or '无p', os.path.basename(h['file']),
             h['box'][0], h['box'][1], h['box'][2], h['box'][3]))
