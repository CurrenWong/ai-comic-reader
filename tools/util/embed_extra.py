# -*- coding: utf-8 -*-
"""给「不在 heads_v4」的样本补算嵌入：chars/heads 的旧版图 + data/refs 上传参考图。

沿用 tools/scratch/embed_eval.py 的同一套预处理，输出：
  data/tmp/emb_extra_<model>.npy / .json
"""
import io
import json
import os
import sys

import numpy as np
import torch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)
try:
    import stub_torchaudio  # noqa
except Exception:
    pass

LEGACY = ['0230_2_1', '0219_1_1', '0514_2_1', '0512_5_1', '0514_4_1', '0542_5_1']
FILES = ['chars/heads/p%s.jpg' % n for n in LEGACY] + [
    'data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
    'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg']
FILES = [f for f in FILES if os.path.exists(f)]
print('待补算 %d 张：%s' % (len(FILES), [os.path.basename(f) for f in FILES]))

MODELS = [('openai/clip-vit-base-patch32', 'clipvitbasepatch32'),
          ('google/siglip-base-patch16-224', 'siglipbasepatch16224'),
          ('facebook/dinov2-small', 'dinov2small')]

from transformers import (AutoImageProcessor, AutoModel, AutoProcessor,  # noqa: E402
                          CLIPModel, CLIPProcessor, SiglipModel)


def build(model_name):
    if 'dinov2' in model_name:
        proc = AutoImageProcessor.from_pretrained(model_name)
        model = AutoModel.from_pretrained(model_name)
        kind = 'dino'
    elif 'siglip' in model_name:
        proc = AutoProcessor.from_pretrained(model_name)
        model = SiglipModel.from_pretrained(model_name)
        kind = 'siglip'
    else:
        proc = CLIPProcessor.from_pretrained(model_name)
        model = CLIPModel.from_pretrained(model_name)
        kind = 'clip'
    model.eval()
    return model, proc, kind


def embed_batch(model, proc, kind, imgs):
    inp = proc(images=imgs, return_tensors='pt')
    with torch.no_grad():
        if kind == 'dino':
            v = model(**inp).last_hidden_state[:, 0]
        elif kind == 'siglip':
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        else:
            vout = model.vision_model(pixel_values=inp['pixel_values'])
            pooled = vout.pooler_output if hasattr(vout, 'pooler_output') else vout[1]
            v = model.visual_projection(pooled)
    v = v / v.norm(dim=-1, keepdim=True)
    return v.numpy().astype('float32')


for model_name, tag in MODELS:
    print('\n加载 %s ...' % model_name, flush=True)
    model, proc, kind = build(model_name)
    out = []
    for i in range(0, len(FILES), 8):
        imgs = [Image.open(f).convert('RGB') for f in FILES[i:i + 8]]
        out.append(embed_batch(model, proc, kind, imgs))
    arr = np.vstack(out)
    np.save('data/tmp/emb_extra_%s.npy' % tag, arr)
    json.dump(FILES, open('data/tmp/emb_extra_%s.json' % tag, 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('写出 data/tmp/emb_extra_%s.npy %s' % (tag, arr.shape))
