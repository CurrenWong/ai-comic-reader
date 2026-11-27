# -*- coding: utf-8 -*-
"""把本轮漏格补切的 18 个头单独拼一张抽查图（P718 那 18 个尤其要查重复/非头）。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
fill = []
for r in rows:
    for h in r.get('heads') or []:
        if h.get('src') == 'page_bottom_fill' and r['page'] in (48, 236, 718, 875, 957):
            fill.append((r['page'], h))
fill.sort(key=lambda t: (t[0], t[1].get('i', 0)))
print('本轮补切头 %d 个' % len(fill))


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


cols, cell, pad = 6, 250, 10
rowsn = (len(fill) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (cell + pad) + 20, rowsn * (cell + 62) + 74), 'white')
d = ImageDraw.Draw(sheet)
d.text((14, 12), '漏格补切的 %d 个头 —— 请抽查：有没有重复、有没有不是头的' % len(fill),
       font=font(28, True), fill='black')
d.text((14, 50), '这些只进了头图库、未进真值表；若发现重复/非头，告诉我页码+编号，我删掉',
       font=font(17), fill=(190, 40, 40))
for i, (pg, h) in enumerate(fill):
    r0, cc = divmod(i, cols)
    ox, oy = 16 + cc * (cell + pad), 74 + r0 * (cell + 62)
    try:
        im = Image.open(h['file']).convert('RGB')
        s = cell / max(im.size)
        sheet.paste(im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s)))),
                    (ox, oy))
    except Exception:
        continue
    d.rectangle([ox - 2, oy - 2, ox + cell + 2, oy + cell + 2], outline=(30, 110, 190), width=3)
    t = ident.get(h['file'])
    lab = 'p%d ｜ %s ｜ sc%.2f%s' % (pg, os.path.basename(h['file']).replace('.jpg', ''),
                                    h.get('score') or 0, (' ｜ 真值 %s' % t) if t else '')
    d.text((ox, oy + cell + 4), lab, font=font(16, True), fill=(30, 110, 190))
p = 'data/tmp/interp5c/补切头_抽查_18个.jpg'
sheet.save(p, quality=88)
print('-> %s %s %d KB' % (p, sheet.size, os.path.getsize(p) // 1024))
