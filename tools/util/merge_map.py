# -*- coding: utf-8 -*-
"""展示「一个人 = 几个簇」：每个命名人物一行，列出参与合并的簇代表头。"""
import sys
import json
import os

from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
UN = json.load(open(os.path.join(ROOT, 'data', 'user_names.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
FINAL = json.load(open(os.path.join(ROOT, 'data', 'final_persons.json'), encoding='utf-8'))
pages = {x['name']: len(x['pages']) for x in FINAL}

CW, CH = 200, 240
W = 260 + CW * 5
H = 20 + len(UN) * (CH + 40)
sheet = Image.new('RGB', (W, H), (252, 251, 248))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('msyh.ttc', 22)
    f2 = ImageFont.truetype('msyh.ttc', 15)
except Exception:
    f = f2 = None

for i, (name, info) in enumerate(UN.items()):
    y = 16 + i * (CH + 40)
    pids = info.get('pids') or []
    pend = info.get('pending') or []
    tag = '%s' % name
    d.text((10, y + 4), tag, fill=(20, 20, 20), font=f)
    d.text((10, y + 32), '%d 页' % pages.get(name, 0), fill=(150, 80, 55), font=f2)
    d.text((10, y + 54), '簇：' + ('、'.join(pids) or '规则筛出'), fill=(90, 90, 90), font=f2)
    if pend:
        d.text((10, y + 76), '待并：' + '、'.join(pend), fill=(160, 160, 160), font=f2)
    x = 260
    for pid in pids[:5]:
        p = by.get(pid)
        if not p:
            continue
        fp = os.path.join(ROOT, p['rep'])
        tile = Image.new('RGB', (CW - 12, CH - 30), (238, 235, 228))
        if os.path.exists(fp):
            im = Image.open(fp).convert('RGB')
            im.thumbnail((CW - 18, CH - 38))
            tile.paste(im, ((tile.size[0] - im.size[0]) // 2, (tile.size[1] - im.size[1]) // 2))
        sheet.paste(tile, (x, y))
        d.text((x + 2, y + CH - 26), pid, fill=(190, 60, 40), font=f2)
        x += CW

sheet.save(os.path.join(ROOT, 'chars', 'img', 'merge_map.jpg'), quality=92)
print('-> chars/img/merge_map.jpg', sheet.size)
for name, info in UN.items():
    print('%-5s %s  页数 %d' % (name, info.get('pids'), pages.get(name, 0)))
