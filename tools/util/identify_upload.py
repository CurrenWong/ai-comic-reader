# -*- coding: utf-8 -*-
"""核对用户上传的图是哪一张产出（尺寸 + 头图级匹配 + 与我发过的各图做整体匹配）。
注意：本模型无法直接"看"图，这里全部用程序比对。
"""
import glob
import io
import json
import os
import sys

import numpy as np
import torch
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, 'tools/pipeline')
try:
    import stub_torchaudio  # noqa
except Exception:
    pass
from transformers import AutoProcessor, SiglipModel  # noqa

NEW = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\2207131ceb7a45cc00887751.png'
im = Image.open(NEW)
print('上传图：%s  %s  %.2f MB' % (im.size, im.mode,
                                 os.path.getsize(NEW) / 1048576))

proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224').eval()


def emb(img):
    with torch.no_grad():
        inp = proc(images=[img], return_tensors='pt')
        v = model.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
        return (v / v.norm(dim=-1, keepdim=True)).numpy()[0]


v_new = emb(im.convert('RGB'))
print('\n=== 与我发过的各图整体比对（SigLIP 余弦）===')
rows = []
for p in sorted(glob.glob('chars/新角色/*.jpg')):
    t = Image.open(p).convert('RGB')
    rows.append((float(v_new @ emb(t)), p, t.size))
for s, p, sz in sorted(rows, reverse=True)[:8]:
    print('  %.4f  %-46s %s' % (s, os.path.basename(p), sz))

# 与明王相关的产出单列
print('\n=== 明王相关产出的尺寸对照 ===')
for p in sorted(glob.glob('chars/新角色/明王*.jpg')):
    print('  %-44s %s' % (os.path.basename(p), Image.open(p).size))
