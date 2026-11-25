# -*- coding: utf-8 -*-
"""对照图：参考裁剪 + top30 + 无限/老君已确认样本（判断这 30 张到底像谁）
+ 写入人物卡 data/characters.json（记录 狗哥=玄离）。
"""
import io
import json
import os
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/新角色'
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

ref2 = json.load(io.open('data/char_ext/明王_ref2.json', encoding='utf-8'))
top = [x[0] for x in ref2['top200'][:30]]
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in ['清凝', '老君', '无限', '玄离']:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
conf = {}
for p in ['无限', '老君', '清凝', '玄离']:
    conf[p] = [k for k in who if who[k] == p]

COLS = 10
CW, CH = 150, 176
rows = 3 + (30 + COLS - 1) // COLS + 1 + (10 + COLS - 1) // COLS
H = 60 + rows * CH
im = Image.new('RGB', (COLS * CW, H), (255, 255, 255))
d = ImageDraw.Draw(im)


def row_label(y, text, color=(30, 60, 110)):
    d.rectangle([0, y, COLS * CW, y + 22], fill=color)
    d.text((8, y + 2), text, fill=(255, 255, 255), font=F_S)


d.rectangle([0, 0, COLS * CW, 56], fill=(30, 60, 110))
d.text((10, 6), '明王参考图检索：这 30 张到底像谁？（对照版）', fill=(255, 255, 255),
       font=F_T)
d.text((10, 28), '上=参考数裁剪 ｜ 中=检索 top30 ｜ 下=无限/老君 已确认样本（对照）｜ '
       '四分类器把 27/30 判成无限，置信 0.65', fill=(205, 225, 250), font=F_S)
y = 60
row_label(y, '① 检索用的参考裁剪（来自你上传的人物卡，已自动定位头部）')
crop = Image.open('data/tmp/ref_crops/best_head.jpg').convert('RGB')
crop.thumbnail((CW * 3 - 10, CH - 10))
im.paste(crop, (8, y + 26))
y += CH
row_label(y, '② 参考图检索 top30（按融合相似度降序）—— 请判断：这是明王还是无限？',
          (110, 40, 40))
for k, fn in enumerate(top[:30]):
    c, r = k % COLS, k // COLS
    t = Image.open(H4 + fn).convert('RGB')
    t.thumbnail((CW - 8, CH - 34))
    im.paste(t, (c * CW + 4, y + 26 + r * CH))
    d.rectangle([c * CW + 4, y + 26 + r * CH, c * CW + 4 + t.width,
                 y + 26 + r * CH + t.height], outline=(110, 40, 40), width=1)
    d.text((c * CW + 4, y + 26 + r * CH + t.height), '%d.%s' % (k + 1, fn[:9]),
           fill=(60, 60, 60), font=F_C)
y += ((30 + COLS - 1) // COLS) * CH
row_label(y, '③ 对照：无限 的已确认样本（你标过的真值）', (20, 120, 80))
for k, fn in enumerate(conf['无限'][:10]):
    t = Image.open(H4 + fn).convert('RGB')
    t.thumbnail((CW - 8, CH - 34))
    im.paste(t, (k * CW + 4, y + 26))
    d.rectangle([k * CW + 4, y + 26, k * CW + 4 + t.width, y + 26 + t.height],
                outline=(20, 120, 80), width=2)
    d.text((k * CW + 4, y + 26 + t.height), fn[:9], fill=(20, 120, 80), font=F_C)
y += CH
row_label(y, '④ 对照：老君 的已确认样本', (200, 40, 40))
for k, fn in enumerate(conf['老君'][:10]):
    t = Image.open(H4 + fn).convert('RGB')
    t.thumbnail((CW - 8, CH - 34))
    im.paste(t, (k * CW + 4, y + 26))
    d.rectangle([k * CW + 4, y + 26, k * CW + 4 + t.width, y + 26 + t.height],
                outline=(200, 40, 40), width=2)
    d.text((k * CW + 4, y + 26 + t.height), fn[:9], fill=(200, 40, 40), font=F_C)
im = im.crop((0, 0, COLS * CW, y + CH))
im.save(os.path.join(OUT, '明王_检索对照.jpg'), quality=92)
print('-> %s/明王_检索对照.jpg' % OUT)

# ---------- 人物卡 ----------
CH_PATH = 'data/characters.json'
chars = json.load(io.open(CH_PATH, encoding='utf-8')) if os.path.exists(CH_PATH) else \
    {'note': '人物卡：角色名 / 别名 / 台词频次 / 相关头图 / 标注状态', 'characters': {}}
C = chars['characters']
C.setdefault('玄离', {})
C['玄离'].update({
    'aliases': sorted(set(C['玄离'].get('aliases', []) + ['狗哥'])),
    'dialogue_count': {'玄离': 16, '狗哥': 35},
    'pages': 39,
    'related_heads': 183 + 28,
    'note': '台词里常被叫「狗哥」（35 次）；另有「玄离」16 次。用户 2026-11-23 确认二者同一人。',
    'status': '已标注（真值表 22 张）'})
C.setdefault('明王', {})
C['明王'].update({
    'aliases': [],
    'dialogue_count': {'明王': 19},
    'pages': 17,
    'related_heads': 69,
    'appearance': '红棕长发、高束发髻、黄绿竖瞳、额间朱砂红痣、金色长条耳坠（来自用户上传人物卡的 VLM 读图）',
    'status': '待确认：参考图检索 top30 已出，但四分类器把 27/30 判成无限 → 需人工判断',
    'ref_image': 'media/59ec4787a867fd5620083abc.png'})
for nm, cnt, pgs, nh in [('郑先生', 9, 8, 48), ('索灵', 10, 7, 28), ('老王', 5, 4, 26),
                         ('李大夫', 6, 4, 24), ('炎帝', 6, 4, 18)]:
    C.setdefault(nm, {}).update({'dialogue_count': {nm: cnt}, 'pages': pgs,
                                 'related_heads': nh, 'status': '待标注'})
chars['not_a_character'] = ['周汝琦', '孙亚', '潘铁右', '刘瓷', '蓝溪镇']
json.dump(chars, io.open(CH_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('-> data/characters.json（已记录 狗哥=玄离）')
print('   角色：%s' % '、'.join(C))
