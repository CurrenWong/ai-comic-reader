# -*- coding: utf-8 -*-
"""补入 p541 那张无限（深蓝中长发/蓝瞳/浅色交领衣），并出最终图。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

rows = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if int(r['page']) != 541:
        continue
    for h in r['heads']:
        rows.append({'file': h['file'], 'desc': h.get('desc') or '', 'panel': r['panel']})

pick = [r for r in rows if '深蓝' in r['desc'] and '交领' in r['desc']]
print('p541 命中：', [(r['panel'], r['desc'][:30]) for r in pick])

names = json.load(open('data/names_k.json', encoding='utf-8'))
wx = names['无限']
for r in pick:
    if r['file'] not in wx['files']:
        wx['files'].append(r['file'])
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('无限共 %d 张' % len(wx['files']))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 155
n = len(wx['files'])
sheet = Image.new('RGB', (CELL * max(5, n), CELL + 24), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(wx['files']):
    t = Image.open(f).convert('RGB')
    t.thumbnail((CELL - 6, CELL - 18))
    sheet.paste(t, (i * CELL + 3, 3))
    d.text((i * CELL + 4, CELL + 2), os.path.basename(f)[:14], fill=(20, 20, 20), font=font)
sheet.save('data/tmp/wuxian_final.jpg', quality=92)
print('-> data/tmp/wuxian_final.jpg')
