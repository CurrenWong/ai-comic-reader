# -*- coding: utf-8 -*-
"""把 6 张只有旧版的条目与其同页的 heads_v4 候选并排，供肉眼找出 v4 对应。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

LEGACY = ['0230_2_1', '0219_1_1', '0514_2_1', '0512_5_1', '0514_4_1', '0542_5_1']
H4 = 'chars/temp/heads_v4'
desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''

v4 = [f for f in os.listdir(H4) if f.endswith('.jpg')]
bypage = {}
for f in v4:
    bypage.setdefault(f[:4], []).append(f)

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 11)
except Exception:
    font = small = ImageFont.load_default()

CELL = 200
ROWH = CELL + 46
W = 260 + CELL * 8
H = ROWH * len(LEGACY) + 40
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
d.text((8, 8), '左列=旧版整格图（用户指认为无限）；右侧=同页 heads_v4 全部候选',
       fill=(180, 0, 0), font=font)

y = 40
for name in LEGACY:
    page, panel, _ = name.split('_')
    lg = 'chars/heads/p%s.jpg' % name
    d.text((8, y + 6), 'p%s 格%s' % (page, panel), fill=(20, 20, 20), font=font)
    if os.path.exists(lg):
        im = Image.open(lg).convert('RGB')
        im.thumbnail((240, CELL))
        sheet.paste(im, (8, y + 30))
    x = 260
    cands = sorted(f for f in bypage.get(page, []))
    for f in cands[:8]:
        p = H4 + '/' + f
        im = Image.open(p).convert('RGB')
        im.thumbnail((CELL - 8, CELL - 8))
        sheet.paste(im, (x + 4, y + 4))
        d.rectangle([x + 2, y + 2, x + CELL - 4, y + CELL - 4], outline=(220, 220, 220))
        d.text((x + 4, y + CELL + 2), f, fill=(120, 120, 120), font=small)
        d.text((x + 4, y + CELL + 16), desc_of.get(p, '')[:22],
               fill=(90, 90, 90), font=small)
        x += CELL
    d.line([(0, y + ROWH - 6), (W, y + ROWH - 6)], fill=(235, 235, 235))
    y += ROWH

sheet.save('data/tmp/legacy_vs_v4.jpg', quality=93)
print('-> data/tmp/legacy_vs_v4.jpg', sheet.size)
for name in LEGACY:
    page = name.split('_')[0]
    print('p%s: %s' % (page, sorted(bypage.get(page, []))))
