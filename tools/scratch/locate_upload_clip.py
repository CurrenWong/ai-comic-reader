# -*- coding: utf-8 -*-
"""用 CLIP 把上传的四格图匹配到原页面 / 头图，定位它出自哪一页哪一格。"""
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
boxes = {
    'L1': (0, 0, int(W * 0.225), int(H * 0.46)),
    'L2': (int(W * 0.235), 0, int(W * 0.465), int(H * 0.46)),
    'L3': (int(W * 0.475), 0, int(W * 0.725), int(H * 0.46)),
    'L4': (int(W * 0.735), 0, W, int(H * 0.46)),
}
tiles = {k: im.crop(b) for k, b in boxes.items()}
for k, v in tiles.items():
    v.resize((224, 224)).save('data/tmp/up2_%s.jpg' % k)

sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'util'))
try:
    import stub_torchaudio  # noqa
except Exception:
    pass
from transformers import CLIPVisionModelWithProjection, CLIPImageProcessor

proc = CLIPImageProcessor.from_pretrained('openai/clip-vit-base-patch32')
model = CLIPVisionModelWithProjection.from_pretrained('openai/clip-vit-base-patch32')
model.eval()


def embed(paths, bs=48):
    out = []
    for i in range(0, len(paths), bs):
        batch = proc(images=[Image.open(p).convert('RGB') for p in paths[i:i + bs]],
                     return_tensors='pt')
        with torch.no_grad():
            out.append(model(**batch).image_embeds.numpy())
    return np.concatenate(out, 0)


# 页面图库
pages = []
for root, _, fs in os.walk('pages'):
    for f in fs:
        if f.lower().endswith(('.jpg', '.png')):
            pages.append(os.path.join(root, f))
print('页面图 %d' % len(pages))
heads = sorted('chars/temp/heads_v4/' + f for f in os.listdir('chars/temp/heads_v4')
               if f.endswith('.jpg'))

P = embed(pages)
H = embed(heads)
T = embed(['data/tmp/up2_%s.jpg' % k for k in tiles])
P /= np.linalg.norm(P, axis=1, keepdims=True)
H /= np.linalg.norm(H, axis=1, keepdims=True)
T /= np.linalg.norm(T, axis=1, keepdims=True)

assign = json.load(open('data/truth_v2.json', encoding='utf-8'))['assign']
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

for i, k in enumerate(tiles):
    sp = P @ T[i]
    sh = H @ T[i]
    tp = int(np.argmax(sp))
    th = int(np.argmax(sh))
    print('\n=== %s ===' % k)
    print('  最像页面: %.3f  %s' % (sp[tp], pages[tp]))
    print('  最像头图: %.3f  %s  p%s  归属=%s | %s'
          % (sh[th], os.path.basename(heads[th]), page_of.get(heads[th], '?'),
             (assign.get(heads[th]) or [None])[0] or '未命名',
             desc_of.get(heads[th], '')[:34]))
    print('  页面 TOP5:', ', '.join('%s(%.3f)' % (os.path.basename(pages[j]), sp[j])
                                    for j in np.argsort(-sp)[:5]))
