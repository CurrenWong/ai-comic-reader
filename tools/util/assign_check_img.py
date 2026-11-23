# -*- coding: utf-8 -*-
"""出「本次自动归入」的校验图：每人一行，取新增簇里的代表图。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))

NEW = {
    '玄离': ['K008', 'K010', 'K036', 'K042', 'K046', 'K069', 'K082', 'K097', 'K106'],
    '无限': ['K018', 'K023', 'K028', 'K030', 'K060', 'K064', 'K066', 'K083', 'K094', 'K108'],
    '老君': ['K019', 'K035', 'K047', 'K051', 'K052', 'K059', 'K096', 'K098'],
}

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
except Exception:
    font = ImageFont.load_default()

CELL = 120
sheet = Image.new('RGB', (CELL * 12 + 110, (CELL + 28) * 3), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for person, cids in NEW.items():
    d.text((4, y + 4), '%s +%d簇' % (person, len(cids)), fill=(20, 20, 20), font=font)
    x = 105
    for cid in cids:
        c = clusters.get(cid)
        if not c:
            continue
        fs = c['files'][:2]
        for f in fs:
            if x > CELL * 12 + 100:
                break
            if not os.path.exists(f):
                continue
            t = Image.open(f).convert('RGB')
            t.thumbnail((CELL - 8, CELL - 8))
            sheet.paste(t, (x, y + 6))
            x += t.size[0] + 4
    y += CELL + 28
sheet.save('data/tmp/auto_assign_check.jpg', quality=92)
print('-> data/tmp/auto_assign_check.jpg')
