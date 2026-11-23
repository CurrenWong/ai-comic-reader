# -*- coding: utf-8 -*-
"""把用户上传的参考图存进仓库，并算出每张头图与参考图的 CLIP 相似度。

参考图 = 无限（用户确认：白额带 + 绿/青瞳 + 深蓝发）
用途：给核对页加「与参考最像」排序，让人一眼看出哪些是真的无限。
"""
import io
import json
import os
import shutil
import sys

import numpy as np
import torch
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
UP = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\f5a0e02e1d98037d8d64e288.png'

os.makedirs('data/refs', exist_ok=True)
im = Image.open(UP).convert('RGB')
W, H = im.size
boxes = {
    'L1': (0, 0, int(W * 0.225), int(H * 0.46)),
    'L2': (int(W * 0.235), 0, int(W * 0.465), int(H * 0.46)),
    'L3': (int(W * 0.475), 0, int(W * 0.725), int(H * 0.46)),
    'L4': (int(W * 0.735), 0, W, int(H * 0.46)),
}
tiles = []
for k, b in boxes.items():
    c = im.crop(b)
    c.save('data/refs/wuxian_%s.jpg' % k)
    tiles.append(c)
shutil.copy2(UP, 'data/refs/wuxian_upload.png')
print('参考图已存 data/refs/（4 块 + 原图）')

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

truth = json.load(open('data/truth_v2.json', encoding='utf-8'))
truth['ref_sim'] = {f: round(float(sims[i]), 4) for i, f in enumerate(heads)}
truth['ref_files'] = ['data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
                      'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg']
json.dump(truth, open('data/truth_v2.json', 'w', encoding='utf-8'),
          ensure_ascii=False)

# 按人物看与参考图的相似度分布
import collections
buckets = collections.defaultdict(list)
for f, v in truth['assign'].items():
    if v[3] == '未命名':
        continue
    buckets[v[0]].append((truth['ref_sim'].get(f, 0), f))
print('\n各人物与「无限参考图」的相似度：')
for p, lst in buckets.items():
    vals = sorted(lst, reverse=True)
    top = ', '.join('p%s(%.3f)' % (json.load(open('data/tmp/truth_table.json',
                                                encoding='utf-8'))['person']
                   .get(p, {}).get('pages', [0])[0] if False else f.split('/')[-1][:4],
                   s) for s, f in vals[:5])
    print('  %-4s n=%-4d 最高 %.3f 中位 %.3f | %s'
          % (p, len(lst), vals[0][0], vals[len(vals) // 2][0], top))
print('\n-> data/truth_v2.json 已带 ref_sim')
