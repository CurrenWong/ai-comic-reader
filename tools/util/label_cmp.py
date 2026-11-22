# -*- coding: utf-8 -*-
"""加标注的对比图（只选两版都有头的格子）。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

v2 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v2.jsonl', encoding='utf-8')}
v3 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v3.jsonl', encoding='utf-8')}

keys = [k for k in v3 if len(v2.get(k, {}).get('heads', [])) >= 2
        and len(v3[k]['heads']) >= 2][:3]

f_big = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
f_sm = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)

CW, CH, LAB, LEFT = 135, 175, 30, 250
W = LEFT + CW * 4 + 20
H = 70 + (CH + LAB) * len(keys) * 2
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
d.text((12, 10), '头框裁图对比', fill=(20, 20, 20), font=f_big)
d.text((12, 38), 'v2 = 按 [x,y,w,h] 解析（框胀大，切到半张脸）｜v3 = 按四角点 [x0,y0,x1,y1]（完整头部）',
       fill=(90, 90, 90), font=f_sm)

y = 70
for k in keys:
    for label, src, color in (('v2 旧解析', v2, (200, 40, 40)),
                              ('v3 四角点', v3, (20, 140, 60))):
        d.text((10, y + 6), label, fill=color, font=f_big)
        for i, h in enumerate(src[k]['heads'][:4]):
            p = h['file']
            if not os.path.exists(p):
                continue
            t = Image.open(p).convert('RGB')
            t.thumbnail((CW - 6, CH - 6))
            sheet.paste(t, (LEFT + i * CW + 3, y + 3))
        d.line([(0, y + CH + LAB - 2), (W, y + CH + LAB - 2)], fill=(230, 230, 230))
        y += CH + LAB
    d.text((10, y + 3), '↑ 格 %s' % k, fill=(130, 130, 130), font=f_sm)
    y += 20

sheet.save('data/tmp/cmp_labeled.jpg', quality=92)
print('-> data/tmp/cmp_labeled.jpg', sheet.size, '格：', keys)
