# -*- coding: utf-8 -*-
"""补充拼图：簇 1294 里拼图未显示的 3 张 + 用户指认排除的 2 张。"""
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/头图聚类/待确认_簇1294_未显示3张与排除2张.jpg'

UNSEEN = ['0858_4_2.jpg', '0891_4_2.jpg', '0945_2_1.jpg']
EXCL = ['0247_3_1.jpg', '0302_3_2.jpg']

font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
cell, gap = 210, 24
items = [('未显示·待确认', f, (0, 110, 0)) for f in UNSEEN] + \
        [('你指认「不是清凝」', f, (190, 0, 0)) for f in EXCL]
W = len(items) * (cell + gap) + gap
H = cell + 78
im = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(im)
d.text((gap, 8), '簇 1294（75 张清凝）的补充核对：左 3 张是上次拼图没显示的，'
                 '右 2 张是你排除的', fill=(20, 20, 20), font=font)
for i, (tag, name, col) in enumerate(items):
    x = gap + i * (cell + gap)
    p = H4 + name
    im_ = Image.open(p).convert('RGB')
    im_.thumbnail((cell - 8, cell - 8))
    im.paste(im_, (x + 4, 52))
    d.rectangle([x, 48, x + cell, 48 + cell], outline=(225, 225, 225))
    d.text((x + 4, 34), tag, fill=col, font=font)
    d.text((x + 4, 54 + cell), name, fill=(70, 70, 70), font=font)
im.save(OUT, quality=93)
print('-> %s %s' % (OUT, im.size))
