# -*- coding: utf-8 -*-
"""看 get_image_features 到底返回什么。"""
import os
import sys

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'util'))
import stub_torchaudio  # noqa: F401

import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

model = CLIPModel.from_pretrained('openai/clip-vit-base-patch32')
proc = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
model.eval()
imgs = [Image.open('chars/temp/heads_v4/0227_4_1.jpg').convert('RGB')]
with torch.no_grad():
    inp = proc(images=imgs, return_tensors='pt')
    out = model.get_image_features(**inp)
    print('type', type(out))
    print('attrs', [a for a in dir(out) if not a.startswith('_')][:12])
    try:
        print('image_embeds', out.image_embeds.shape)
    except Exception as e:
        print('no image_embeds', e)
    o2 = model(**inp)
    print('forward image_embeds', o2.image_embeds.shape)
