# -*- coding: utf-8 -*-
"""下载并试跑 CLIP 图像嵌入（CPU）。"""
import os
import time

os.chdir(r'D:\Project\AI_comic_reader')
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')

from transformers import CLIPModel, CLIPProcessor  # noqa: E402

t0 = time.time()
name = 'openai/clip-vit-base-patch32'
print('加载 %s ...' % name, flush=True)
model = CLIPModel.from_pretrained(name)
proc = CLIPProcessor.from_pretrained(name)
print('加载完成 %.1f 秒' % (time.time() - t0), flush=True)

from PIL import Image  # noqa: E402

img = Image.open('chars/temp/heads_v4/0227_4_1.jpg').convert('RGB')
import torch  # noqa: E402

with torch.no_grad():
    inp = proc(images=[img], return_tensors='pt')
    out = model.get_image_features(**inp)
v = out[0]
v = v / v.norm()
print('嵌入维度', tuple(v.shape), '前 5 维', [round(float(x), 3) for x in v[:5]])
print('单张耗时 %.2f 秒（CPU）' % (time.time() - t0))
