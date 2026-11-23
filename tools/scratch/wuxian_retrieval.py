# -*- coding: utf-8 -*-
"""用用户上传的参考图做「同角色检索」：找出全库里最像它的头图。

分类失败（老君↔无限互串），但用作图检索找"同一个人"是另一回事。
输出：
  data/tmp/wuxian_retrieval.jpg  TOP 40 检索结果拼图
  data/tmp/wuxian_vs_lao.jpg     无限参考 / 老君种子 / 无限种子 三列对照
"""
import io
import json
import os
import sys

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
UP = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\f5a0e02e1d98037d8d64e288.png'

im = Image.open(UP).convert('RGB')
W, H = im.size
boxes = {
    'L1': (0, 0, int(W * 0.225), int(H * 0.46)),
    'L2': (int(W * 0.235), 0, int(W * 0.465), int(H * 0.46)),
    'L3': (int(W * 0.475), 0, int(W * 0.725), int(H * 0.46)),
    'L4': (int(W * 0.735), 0, W, int(H * 0.46)),
}
tiles = [im.crop(b) for b in boxes.values()]

sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'util'))
try:
    import stub_torchaudio  # noqa
except Exception:
    pass
from transformers import CLIPVisionModelWithProjection, CLIPImageProcessor

proc = CLIPImageProcessor.from_pretrained('openai/clip-vit-base-patch32')
model = CLIPVisionModelWithProjection.from_pretrained('openai/clip-vit-base-patch32')
model.eval()


def embed(imgs, bs=48):
    out = []
    for i in range(0, len(imgs), bs):
        batch = proc(images=imgs[i:i + bs], return_tensors='pt')
        with torch.no_grad():
            out.append(model(**batch).image_embeds.numpy())
    return np.concatenate(out, 0)


heads = sorted('chars/temp/heads_v4/' + f for f in os.listdir('chars/temp/heads_v4')
               if f.endswith('.jpg'))
He = embed([Image.open(f).convert('RGB') for f in heads])
Te = embed([t.resize((224, 224)) for t in tiles])
He /= np.linalg.norm(He, axis=1, keepdims=True)
Te /= np.linalg.norm(Te, axis=1, keepdims=True)
q = Te.mean(axis=0)
q /= np.linalg.norm(q)
sims = He @ q
top = np.argsort(-sims)[:40]

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])
assign = json.load(open('data/truth_v2.json', encoding='utf-8'))['assign']
seeds = json.load(open('data/truth_seeds.json', encoding='utf-8'))
seed_of = {}
for p, its in seeds.items():
    for it in its:
        seed_of[it['file']] = p

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

CELL = 130
cols = 10
rows = 4
sheet = Image.new('RGB', (cols * CELL, rows * (CELL + 26)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, t in enumerate(top):
    f = heads[t]
    x, y = (i % cols) * CELL, (i // cols) * (CELL + 26)
    im2 = Image.open(f).convert('RGB')
    im2.thumbnail((CELL - 8, CELL - 8))
    sheet.paste(im2, (x + 4, y + 4))
    a = assign.get(f)
    d.text((x + 4, y + CELL - 20), 'p%s %.3f' % (page_of.get(f, 0), sims[t]),
           fill=(90, 90, 90), font=small)
    d.text((x + 4, y + CELL - 6), '%s%s' % ((a[0] if a else None) or '未命名',
                                          ('★' if seed_of.get(f) else '')),
           fill=(200, 0, 0) if seed_of.get(f) else (110, 110, 110), font=small)
sheet.save('data/tmp/wuxian_retrieval.jpg', quality=93)
print('-> data/tmp/wuxian_retrieval.jpg（TOP40，★=当前种子）')
for t in top[:15]:
    f = heads[t]
    a = assign.get(f)
    print('  %.3f p%-5s %-5s %s' % (sims[t], page_of.get(f, 0),
                                    (a[0] if a else None) or '未命名',
                                    desc_of.get(f, '')[:32]))

# 三列对照：参考 / 老君种子 / 无限种子
ref = tiles[0].resize((CELL - 8, CELL - 8))
lao = [it['file'] for it in seeds['老君']]
wux = [it['file'] for it in seeds['无限']]
sheet2 = Image.new('RGB', (3 * CELL, 10 * (CELL + 26)), (255, 255, 255))
d2 = ImageDraw.Draw(sheet2)
cols2 = [('参考(无限)', [None] + [None]), ('老君种子', lao), ('无限种子', wux)]
d2.text((4, 2), '用户上传=无限', fill=(200, 0, 0), font=font)
for col, (title, lst) in enumerate(cols2):
    for row in range(10):
        x, y = col * CELL, row * (CELL + 26)
        if col == 0:
            if row == 0:
                sheet2.paste(ref, (x + 4, y + 4))
            d2.text((x + 4, y + CELL - 6), '参考图', fill=(200, 0, 0), font=small)
            continue
        f = lst[row] if row < len(lst) else None
        if f and os.path.exists(f):
            im2 = Image.open(f).convert('RGB')
            im2.thumbnail((CELL - 8, CELL - 8))
            sheet2.paste(im2, (x + 4, y + 4))
            d2.text((x + 4, y + CELL - 20), 'p%s' % page_of.get(f, 0),
                    fill=(90, 90, 90), font=small)
            d2.text((x + 4, y + CELL - 6), (desc_of.get(f) or '')[:14],
                    fill=(110, 110, 110), font=small)
    d2.text((col * CELL + 4, 2), title, fill=(20, 20, 20), font=font)
sheet2.save('data/tmp/wuxian_vs_lao.jpg', quality=93)
print('-> data/tmp/wuxian_vs_lao.jpg')
