# -*- coding: utf-8 -*-
"""p0957 页底补切（格划分未覆盖带 y≈736-1000）：切头 → 登记权威记录(带 bbox_page)
   → 三模型补算嵌入 → 供 step06b/D 层使用。纯本地，0 API。"""
import io
import json
import os
import sys
import types
import importlib.machinery

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import numpy as np
from PIL import Image
import step06_heads as S

PG = 957
PANEL_ID = '7'                      # 虚拟格（页底未覆盖带）
BAND = (736, 1000)                  # 归一化 y 范围
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
im = Image.open(idx[PG]['file']).convert('RGB')
W, H = im.size
y0, y1 = int(BAND[0] / 1000 * H), int(BAND[1] / 1000 * H)
crop = im.crop((0, y0, W, y1))
big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
bw, bh = big.size
boxes, scores = S.detect_tiled(big, 0.25)
kept = S.filter_boxes(boxes, scores, bw, bh)
print('页底带 %s：%dx%d（×3 后 %dx%d）→ 候选 %d，通过过滤 %d'
      % (BAND, crop.size[0], crop.size[1], bw, bh, len(boxes), len(kept)))

new = []
for i, (a, b, c, d, sc) in enumerate(sorted(kept, key=lambda t: -t[4]), 1):
    fn = '%04d_%s_%d.jpg' % (PG, PANEL_ID, i)
    fp = os.path.join('chars/temp/heads_v4', fn)
    big.crop((a, b, c, d)).save(fp, quality=93)
    gx0 = a / bw * 1000
    gy0 = BAND[0] + b / bh * (BAND[1] - BAND[0])
    gw = (c - a) / bw * 1000
    gh = (d - b) / bh * (BAND[1] - BAND[0])
    new.append({'i': i, 'bbox_page': [round(gx0, 1), round(gy0, 1), round(gw, 1),
                                      round(gh, 1)], 'score': round(sc, 3),
                'desc': '页底补切（格划分未覆盖带）', 'file': fp.replace('\\', '/'),
                'size': [c - a, d - b], 'src': 'page_bottom_fill'})
    print('   -> %s %s 页面位置[%.0f,%.0f,%.0f,%.0f] sc=%.2f'
          % (fn, (c - a, d - b), gx0, gy0, gw, gh, sc))

rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
key = '%d_%s' % (PG, PANEL_ID)
if any(r.get('key') == key for r in rows):
    print('记录已存在 %s（跳过登记）' % key)
elif new:
    rows.append({'key': key, 'page': PG, 'panel': PANEL_ID, 'n_cand': len(new),
                 'heads': new, 'rejected': [],
                 'note': 'page_bottom_fill(格划分未覆盖 y≈736-1000)',
                 'chapter': None, 'src': 'step06_heads+page_fill',
                 'heads_src': 'chars/temp/heads_v4'})
    rows.sort(key=lambda r: (int(r['page']), str(r['panel'])))
    with io.open('data/heads_v4.jsonl', 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('已登记 %s（记录 %d 格）' % (key, len(rows)))

# ---- 三模型补算嵌入（各自维度校验，不混算）----
import torch
from transformers import AutoProcessor, SiglipModel
SPEC = [('siglip', 'google/siglip-base-patch16-224', 'data/tmp/emb_siglipbasepatch16224',
         'siglip'),
        ('clip', 'openai/clip-vit-base-patch32', 'data/tmp/emb_clipvitbasepatch32', 'clip'),
        ('dino', 'facebook/dinov2-small', 'data/tmp/emb_dinov2small', 'dino')]
from transformers import CLIPModel, AutoModel


def to_vec(v):
    if torch.is_tensor(v):
        return v
    for at in ('pooler_output', 'image_embeds', 'last_hidden_state'):
        t = getattr(v, at, None)
        if torch.is_tensor(t):
            return t[:, 0] if (at == 'last_hidden_state' and t.dim() == 3) else t
    raise RuntimeError('取不到嵌入')


files_new = [n['file'] for n in new]
if files_new:
    for mk, mid, pre, kind in SPEC:
        fs = json.load(io.open(pre + '.json', encoding='utf-8'))
        todo = [f for f in files_new if f not in set(fs)]
        if not todo:
            print('  %-6s 已有，跳过' % mk)
            continue
        proc = AutoProcessor.from_pretrained(mid)
        if kind == 'clip':
            model = CLIPModel.from_pretrained(mid)
        elif kind == 'dino':
            model = AutoModel.from_pretrained(mid)
        else:
            model = SiglipModel.from_pretrained(mid)
        model.eval()
        imgs = [Image.open(p).convert('RGB') for p in todo]
        inp = proc(images=imgs, return_tensors='pt')
        with torch.no_grad():
            if kind == 'clip':
                v = to_vec(model.get_image_features(**inp))
            elif kind == 'dino':
                v = to_vec(model(**inp))
            else:
                v = to_vec(model.get_image_features(**inp))
        v = (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')
        H_old = np.load(pre + '.npy').astype('float32')
        if H_old.shape[1] != v.shape[1]:
            print('  ⚠️ %s 维度不符（%d vs %d）→ 不写回' % (mk, H_old.shape[1], v.shape[1]))
            continue
        np.save(pre + '.npy', np.vstack([H_old, v]))
        json.dump(list(fs) + todo, io.open(pre + '.json', 'w', encoding='utf-8'),
                  ensure_ascii=False)
        print('  %-6s 补算 %d 张（%d → %d）' % (mk, len(todo), len(fs), len(fs) + len(todo)))
