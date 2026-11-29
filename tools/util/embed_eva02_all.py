# -*- coding: utf-8 -*-
"""全库 EVA02(res=224) 编码 —— 可断点续跑，每张约 1.4 秒，全库约 1.3 小时。

  python tools/util/embed_eva02_all.py --limit 800     # 跑 800 张然后退出（可续）
  python tools/util/embed_eva02_all.py                  # 跑到完
"""
import io
import json
import os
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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
H4 = 'chars/temp/heads_v4/'
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
OUT = 'data/tmp/emb_eva02_r224.npy'
OUTJ = 'data/tmp/emb_eva02_r224.json'
RES = 224
torch.set_num_threads(os.cpu_count() or 8)

LIMIT = 0
for a in sys.argv[1:]:
    if a.startswith('--limit'):
        LIMIT = int(a.split('=')[1]) if '=' in a else int(a.split()[1])

import timm
from safetensors.torch import load_file
import torchvision.transforms as T
from torchvision.transforms import InterpolationMode
from timm.models.vision_transformer import resample_abs_pos_embed

cfg = json.load(io.open(os.path.join(TAGGER, 'config.json'), encoding='utf-8'))
sd = load_file(os.path.join(TAGGER, 'model.safetensors'))
model = timm.create_model(cfg['architecture'], pretrained=False,
                          num_classes=cfg['num_classes'], swiglu_mlp=True,
                          img_size=RES)
try:
    sd['pos_embed'] = resample_abs_pos_embed(sd['pos_embed'],
                                             new_size=[RES // 14, RES // 14],
                                             num_prefix_tokens=1, verbose=False)
except TypeError:
    sd['pos_embed'] = resample_abs_pos_embed(sd['pos_embed'],
                                             new_size=[RES // 14, RES // 14],
                                             num_prefix_tokens=1)
miss, unexp = model.load_state_dict(sd, strict=False)
assert not unexp and not miss, (miss, unexp)
model.eval()
pre = T.Compose([T.Resize((RES, RES), interpolation=InterpolationMode.BICUBIC),
                 T.ToTensor(), T.Normalize([0.5] * 3, [0.5] * 3)])

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
if os.path.exists(OUT) and os.path.exists(OUTJ):
    F = np.load(OUT)
    files = json.load(io.open(OUTJ, encoding='utf-8'))
    assert len(files) == F.shape[0], (len(files), F.shape)
else:
    F = np.zeros((0, 1024), dtype='float32')
    files = []
done = set(files)
todo = [h for h in heads if h not in done]
print('已编码 %d / %d，本轮待跑 %d 张' % (len(files), len(heads), len(todo)))
if LIMIT and len(todo) > LIMIT:
    todo = todo[:LIMIT]

BATCH = 16
t0 = time.time()
for i in range(0, len(todo), BATCH):
    chunk = todo[i:i + BATCH]
    with torch.no_grad():
        b = torch.stack([pre(Image.open(k).convert('RGB')) for k in chunk])
        f = model.forward_head(model.forward_features(b), pre_logits=True).numpy()
    F = np.vstack([F, f])
    files.extend(chunk)
    if (i + BATCH) % 160 == 0 or i + BATCH >= len(todo):
        np.save(OUT, F)
        json.dump(files, io.open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False)
        el = time.time() - t0
        done_n = i + len(chunk)
        print('  %d/%d  %.0fs  %.2f s/张  剩余约 %.0f 分钟'
              % (done_n, len(todo), el, el / done_n,
                 (len(todo) - done_n) * el / done_n / 60), flush=True)

print('本轮完成 %d 张，累计 %d / %d，总耗时 %.1f 分钟'
      % (len(todo), len(files), len(heads), (time.time() - t0) / 60))
