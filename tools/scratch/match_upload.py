# -*- coding: utf-8 -*-
"""把用户上传的拼图切成小块，用 CLIP 匹配回仓库头图，看它们被归给了谁。"""
import io
import json
import os
import sys

import numpy as np
import torch
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
UP = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\f5a0e02e1d98037d8d64e288.png'

im = Image.open(UP).convert('RGB')
W, H = im.size
print('上传图尺寸', im.size)

# 手动切：上排 4 张 + 下排 2 块
tiles = {
    'L1': (0, 0, int(W * 0.22), int(H * 0.45)),
    'L2': (int(W * 0.23), 0, int(W * 0.47), int(H * 0.45)),
    'L3': (int(W * 0.48), 0, int(W * 0.73), int(H * 0.45)),
    'L4': (int(W * 0.74), 0, W, int(H * 0.45)),
}
crops = {}
for k, box in tiles.items():
    c = im.crop(box)
    c = c.resize((224, 224))
    crops[k] = c
    c.save('data/tmp/up_%s.jpg' % k)

# CLIP 嵌入
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'util'))
try:
    import stub_torchaudio  # noqa: F401  环境里 torchaudio 坏了，先打桩
except Exception:
    pass
from transformers import CLIPVisionModelWithProjection, CLIPImageProcessor
proc = CLIPImageProcessor.from_pretrained('openai/clip-vit-base-patch32')
model = CLIPVisionModelWithProjection.from_pretrained('openai/clip-vit-base-patch32')
model.eval()


def embed(paths, bs=64):
    out = []
    for i in range(0, len(paths), bs):
        batch = proc(images=[Image.open(p).convert('RGB') for p in paths[i:i + bs]],
                     return_tensors='pt')
        with torch.no_grad():
            f = model(**batch).image_embeds
        out.append(f.numpy())
    return np.concatenate(out, 0)


head_dir = 'chars/temp/heads_v4'
heads = sorted(head_dir + '/' + f for f in os.listdir(head_dir) if f.endswith('.jpg'))
print('仓库头图', len(heads))
H_emb = embed(heads)
T_emb = embed(['data/tmp/up_%s.jpg' % k for k in tiles])
H_emb /= np.linalg.norm(H_emb, axis=1, keepdims=True)
T_emb /= np.linalg.norm(T_emb, axis=1, keepdims=True)

truth = json.load(open('data/truth_v2.json', encoding='utf-8'))
assign = truth['assign']
seeds = json.load(open('data/truth_seeds.json', encoding='utf-8'))
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

seed_of = {}
for p, its in seeds.items():
    for it in its:
        seed_of[it['file']] = p

for i, k in enumerate(tiles):
    sims = T_emb[i] @ H_emb.T
    top = np.argsort(-sims)[:5]
    print('\n=== %s ===' % k)
    for t in top:
        f = heads[t]
        a = assign.get(f)
        print('  %.3f  %-32s p%-5s 当前归属=%-5s 种子=%-4s | %s'
              % (sims[t], os.path.basename(f), page_of.get(f, '?'),
                 (a[0] or '未命名') if a else '未收录',
                 seed_of.get(f, '-'), desc_of.get(f, '')[:30]))
