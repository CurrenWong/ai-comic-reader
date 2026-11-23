# -*- coding: utf-8 -*-
"""取动漫人脸识别模型（AK391/anime-face，ArcFace 系），并试跑。"""
import os
import sys

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'util'))
import stub_torchaudio  # noqa: F401

import torch

print('尝试 torch.hub.load AK391/anime-face ...', flush=True)
try:
    m = torch.hub.load('AK391/anime-face', 'resnet34', device='cpu', pretrained=True)
    m.eval()
    print('加载成功')
    from PIL import Image
    import numpy as np
    img = Image.open('chars/temp/heads_v4/0227_4_1.jpg').convert('RGB').resize((112, 112))
    arr = np.array(img).astype('float32')[:, :, ::-1] / 255.0
    x = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0)
    with torch.no_grad():
        emb = m(x)
    e = torch.nn.functional.normalize(emb, dim=1)
    print('嵌入维度', tuple(e.shape), '前 5 维', [round(float(v), 3) for v in e[0][:5]])
except Exception as e:
    print('失败：', str(e)[:300])
