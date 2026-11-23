# -*- coding: utf-8 -*-
"""给 heads_v4 里还没有嵌入的头图补算（三个模型），追加到 data/tmp/emb_<tag>.npy/.json。

预处理与 tools/util/embed_extra.py（即 tools/scratch/embed_eval.py）完全一致。
"""
import glob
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

from transformers import (AutoImageProcessor, AutoModel, AutoProcessor,  # noqa
                          CLIPModel, CLIPProcessor, SiglipModel)

MODELS = [('openai/clip-vit-base-patch32', 'clipvitbasepatch32'),
          ('google/siglip-base-patch16-224', 'siglipbasepatch16224'),
          ('facebook/dinov2-small', 'dinov2small')]

all_heads = sorted('chars/temp/heads_v4/' + os.path.basename(p)
                   for p in glob.glob('chars/temp/heads_v4/*.jpg'))
print('heads_v4 共 %d 张' % len(all_heads))


def build(model_name):
    if 'dinov2' in model_name:
        return (AutoModel.from_pretrained(model_name),
                AutoImageProcessor.from_pretrained(model_name), 'dino')
    if 'siglip' in model_name:
        return (SiglipModel.from_pretrained(model_name),
                AutoProcessor.from_pretrained(model_name), 'siglip')
    return (CLIPModel.from_pretrained(model_name),
            CLIPProcessor.from_pretrained(model_name), 'clip')


def embed(model, proc, kind, imgs):
    inp = proc(images=imgs, return_tensors='pt')
    with torch.no_grad():
        if kind == 'dino':
            v = model(**inp).last_hidden_state[:, 0]
        elif kind == 'siglip':
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        else:
            vo = model.vision_model(pixel_values=inp['pixel_values'])
            pooled = vo.pooler_output if hasattr(vo, 'pooler_output') else vo[1]
            v = model.visual_projection(pooled)
    return (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')


for model_name, tag in MODELS:
    base = 'data/tmp/emb_%s' % tag
    files = json.load(io.open(base + '.json', encoding='utf-8'))
    have = {f.replace('\\', '/') for f in files}
    miss = [f for f in all_heads if f not in have]
    if not miss:
        print('%-20s 无缺失（%d 条）' % (tag, len(files)))
        continue
    print('%-20s 补算 %d 张 ...' % (tag, len(miss)), flush=True)
    model, proc, kind = build(model_name)
    model.eval()
    out = []
    for i in range(0, len(miss), 8):
        imgs = [Image.open(f).convert('RGB') for f in miss[i:i + 8]]
        out.append(embed(model, proc, kind, imgs))
    arr = np.vstack(out)
    old = np.load(base + '.npy')
    np.save(base + '.npy', np.vstack([old, arr]))
    json.dump(files + miss, io.open(base + '.json', 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('  %s → %d 条（原 %d + 新 %d）' % (tag, len(files) + len(miss),
                                            len(files), len(arr)))
