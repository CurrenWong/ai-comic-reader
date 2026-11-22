# -*- coding: utf-8 -*-
"""给指定 pid 出证卡（头像 + 带台词的两格 + 我的推测）。"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
ROWS = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'panels.jsonl'), encoding='utf-8')]
by_page = {r['page']: r for r in ROWS}

pids = sys.argv[1].split(',')
OUT = os.path.join(ROOT, 'chars', 'cards_%s.jpg' % '_'.join(pids))

where = {}
for r in ROWS:
    for pn in r['panels']:
        d = (pn.get('dialogue') or '').strip()
        for pid in (pn.get('persons') or []):
            if d:
                where.setdefault(pid, []).append((r['page'], pn.get('id'), d, pn.get('bbox')))

CW, HH, CH = 1000, 150, 200
H = 10 + len(pids) * (CH + 16)
sheet = Image.new('RGB', (CW, H), (252, 251, 248))
dr = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('msyh.ttc', 19)
    f2 = ImageFont.truetype('msyh.ttc', 15)
except Exception:
    f = f2 = None

for i, pid in enumerate(pids):
    p = by[pid]
    y = 10 + i * (CH + 16)
    fp = os.path.join(ROOT, p['rep'])
    if os.path.exists(fp):
        im = Image.open(fp).convert('RGB')
        im.thumbnail((HH - 8, CH - 8))
        sheet.paste(im, (12, y + (CH - im.size[1]) // 2))
    dr.text((HH + 4, y + 2), '%s ｜ %d章/%d页 ｜ %s' % (pid, p['n_chapters'], len(p['pages']),
                                                       (p['rep_desc'] or '')[:40]),
            fill=(20, 20, 20), font=f)
    items = sorted(where.get(pid, []), key=lambda t: -len(t[2]))[:3]
    for k, (page, panel, dlg, bbox) in enumerate(items):
        dr.text((HH + 4, y + 30 + k * 34), 'p%-4d「%s」' % (page, dlg[:34]), fill=(150, 80, 55), font=f2)
    dr.line([(8, y + CH + 6), (CW - 8, y + CH + 6)], fill=(232, 228, 218))

sheet.save(OUT, quality=92)
print('->', OUT, sheet.size)
