# -*- coding: utf-8 -*-
"""p0957 的 p10（侧脸，检测器漏检）：用 C 层人物框的**上部 45%** 当头的代偿，登记 + 三模型嵌入。
   试验性：这不是检测器的头，是人物框上部裁切，只进头图库不进真值表（身份待用户确认）。"""
import io
import json
import os
import sys
import types
import importlib.machinery

os.chdir(r'D:\Project\AI_comic_reader')
if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor, SiglipModel, CLIPModel, AutoModel

PG, REF = 957, 'p10'
C = {int(k): v for k, v in json.load(io.open('data/tmp/interp5/c_layer.json',
                                            encoding='utf-8')).items()}
p = next(x for x in C[PG]['people'] if x.get('ref') == REF)
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
im = Image.open(idx[PG]['file']).convert('RGB')
W, H = im.size
x0, y0, x1, y1 = [float(v) for v in p['bbox']]
top = y0 + (y1 - y0) * 0.45                      # 取人物框上部 45%
crop = im.crop((int(x0 / 1000 * W), int(y0 / 1000 * H), int(x1 / 1000 * W),
                int(top / 1000 * H)))
big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
fp = 'chars/temp/heads_v4/0957_7_3.jpg'
big.save(fp, quality=93)
print('p10 代偿头：人物框 %s 上部 45%% → %s %s'
      % ([round(v) for v in p['bbox']], fp, crop.size))
new = {'i': 3, 'bbox_page': [round(x0, 1), round(y0, 1), round(x1 - x0, 1),
                            round(top - y0, 1)],
       'score': 0.0, 'desc': '人物框上部代偿（侧脸，检测器漏检 p957 p10；试验性）',
       'file': fp, 'size': list(crop.size), 'src': 'person_top_fallback'}
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
key = '%d_7' % PG
rec = next((r for r in rows if r.get('key') == key), None)
if rec and not any(h['file'] == fp for h in rec['heads']):
    rec['heads'].append(new)
    with io.open('data/heads_v4.jsonl', 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('已登记进 %s（该格现有 %d 个头）' % (key, len(rec['heads'])))

SPEC = [('siglip', 'google/siglip-base-patch16-224', 'data/tmp/emb_siglipbasepatch16224',
         'siglip'),
        ('clip', 'openai/clip-vit-base-patch32', 'data/tmp/emb_clipvitbasepatch32', 'clip'),
        ('dino', 'facebook/dinov2-small', 'data/tmp/emb_dinov2small', 'dino')]


def to_vec(v):
    if torch.is_tensor(v):
        return v
    for at in ('pooler_output', 'image_embeds', 'last_hidden_state'):
        t = getattr(v, at, None)
        if torch.is_tensor(t):
            return t[:, 0] if (at == 'last_hidden_state' and t.dim() == 3) else t
    raise RuntimeError('取不到嵌入')


for mk, mid, pre, kind in SPEC:
    fs = json.load(io.open(pre + '.json', encoding='utf-8'))
    if fp in fs:
        print('  %-6s 已有' % mk)
        continue
    proc = AutoProcessor.from_pretrained(mid)
    model = CLIPModel.from_pretrained(mid) if kind == 'clip' else (
        AutoModel.from_pretrained(mid) if kind == 'dino' else SiglipModel.from_pretrained(mid))
    model.eval()
    inp = proc(images=[crop], return_tensors='pt')
    with torch.no_grad():
        v = to_vec(model.get_image_features(**inp)) if kind != 'dino' else to_vec(model(**inp))
    v = (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')
    H_old = np.load(pre + '.npy').astype('float32')
    if H_old.shape[1] != v.shape[1]:
        print('  ⚠️ %s 维度不符 → 跳过' % mk)
        continue
    np.save(pre + '.npy', np.vstack([H_old, v]))
    json.dump(list(fs) + [fp], io.open(pre + '.json', 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('  %-6s 补算 1 张（%d → %d）' % (mk, len(fs), len(fs) + 1))
