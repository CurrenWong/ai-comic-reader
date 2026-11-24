# -*- coding: utf-8 -*-
"""EVA02 分辨率/速度权衡：448 太慢（34 分钟/159 张 → 全库 12 小时），
测 224/320 的精度与速度，够不够支撑全库重算。"""
import io
import json
import os
import platform
import sys
import time

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
try:
    import stub_torchaudio  # noqa
except Exception:
    pass

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
torch.set_num_threads(os.cpu_count() or 8)

print('CPU: %s  逻辑核 %s  物理核 %s'
      % (platform.processor() or platform.machine(),
         os.cpu_count(),
         __import__('subprocess').run(
             ['powershell', '-NoProfile', '-Command',
              '(Get-CimInstance Win32_Processor).NumberOfCores'],
             capture_output=True, text=True).stdout.strip()))

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[en['file'].replace('\\', '/')] = p
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
lab = [k for k in heads if k in who]
y = np.array([who[k] for k in lab])

import timm
from safetensors.torch import load_file

cfg = json.load(io.open(os.path.join(TAGGER, 'config.json'), encoding='utf-8'))
sd = load_file(os.path.join(TAGGER, 'model.safetensors'))

import torchvision.transforms as T
from torchvision.transforms import InterpolationMode
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()


def ev(X, name):
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    pred = cross_val_predict(make_pipeline(StandardScaler(),
                                           LogisticRegression(max_iter=5000, C=0.05)),
                              Xn, y, cv=loo)
    cen = {p: Xn[y == p].mean(0) for p in PEOPLE}
    cen = {p: v / np.linalg.norm(v) for p, v in cen.items()}
    cp = np.array([max(cen, key=lambda p: float(Xn[i] @ cen[p])) for i in range(len(y))])
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
    print('   %-22s 逻辑回归 %5.1f%%  类中心 %5.1f%%   '
          % (name, (pred == y).mean() * 100, (cp == y).mean() * 100)
          + ' '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE), flush=True)
    return (pred == y).mean()


def run_res(res, batch=16):
    m = timm.create_model(cfg['architecture'], pretrained=False,
                          num_classes=cfg['num_classes'], swiglu_mlp=True,
                          img_size=res)
    # pos_embed 需要插值重采样
    from timm.models.vision_transformer import resample_abs_pos_embed
    sd2 = dict(sd)
    try:
        sd2['pos_embed'] = resample_abs_pos_embed(
            sd['pos_embed'], new_size=[res // 14, res // 14],
            num_prefix_tokens=1, interpolate_offset=0.5, verbose=False)
    except TypeError:
        sd2['pos_embed'] = resample_abs_pos_embed(
            sd['pos_embed'], new_size=[res // 14, res // 14],
            num_prefix_tokens=1, verbose=False)
    miss, unexp = m.load_state_dict(sd2, strict=False)
    print('   [res=%d] missing=%d unexp=%d' % (res, len(miss), len(unexp)))
    m.eval()
    pre = T.Compose([T.Resize((res, res), interpolation=InterpolationMode.BICUBIC),
                     T.ToTensor(), T.Normalize([0.5] * 3, [0.5] * 3)])
    F, t0 = [], time.time()
    with torch.no_grad():
        for i in range(0, len(lab), batch):
            b = torch.stack([pre(Image.open(k).convert('RGB')) for k in lab[i:i + batch]])
            F.append(m.forward_head(m.forward_features(b), pre_logits=True).numpy())
            if i % 64 == 0:
                print('      %d/%d %.0fs' % (i, len(lab), time.time() - t0), flush=True)
    F = np.vstack(F)
    dt = time.time() - t0
    print('   [res=%d] %d 张用时 %.0fs → %.2f s/张 → 全库 3414 张约 %.1f 小时'
          % (res, len(lab), dt, dt / len(lab), dt / len(lab) * 3414 / 3600))
    return F


for res in (224, 336):
    print('\n=== EVA02 res=%d ===' % res)
    F = run_res(res)
    np.save('data/tmp/feat_eva02_r%d.npy' % res, F)
    ev(F, 'EVA02 %d 特征' % res)
