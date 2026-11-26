# -*- coding: utf-8 -*-
"""量化"域不匹配"：同页同格，heads_v4 紧裁剪头图 vs 我用人物框上55%导出的头图，
   各自对 229 条已命名锚点做 SigLIP 检索，比 top-1 相似度与身份命中率。
   零 API 成本。
"""
import io
import json
import os
import re
import sys
import types
import importlib.machinery
from collections import defaultdict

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
from transformers import AutoProcessor, SiglipModel

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
FIN = json.load(io.open('data/tmp/pilot5/final.json', encoding='utf-8'))
PAGES = [r['page'] for r in FIN]

# heads_v4 的 (页, 格) → 紧裁剪头图
hp = defaultdict(list)
for f in sorted(os.listdir('chars/temp/heads_v4')):
    mm = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
    if mm and int(mm.group(1)) in PAGES:
        hp[(int(mm.group(1)), int(mm.group(2)))].append('chars/temp/heads_v4/' + f)

proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()


def embed(paths):
    out = []
    for i in range(0, len(paths), 16):
        ims = [Image.open(p).convert('RGB') for p in paths[i:i + 16]]
        inp = proc(images=ims, return_tensors='pt')
        with torch.no_grad():
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        v = v / v.norm(dim=-1, keepdim=True)
        out.append(v.numpy().astype('float32'))
    return np.vstack(out) if out else np.zeros((0, 768), 'float32')


def score(vecs, label_paths):
    """跳过自身后取最近邻；label_paths 给真值（可为 None）"""
    res = []
    sims = vecs @ H.T
    for k in range(len(vecs)):
        order = np.argsort(-sims[k])
        top = None
        for j in order[:5]:
            if label_paths and hf[j] == label_paths[k]:
                continue
            top = j
            break
        if top is None:
            continue
        nn = hf[top]
        res.append((float(sims[k][top]), ident.get(nn), label_paths[k] if label_paths else None))
    return res


# A 组：heads_v4 紧裁剪（已命名的可算准确率，未命名的只能看相似度）
A_paths, A_true = [], []
for (pg, pn), fs in sorted(hp.items()):
    for f in fs:
        A_paths.append(f)
        A_true.append(f if f in ident else None)
embA = embed(A_paths)
resA = score(embA, [p if p in ident else None for p in A_paths])
namedA = [(s, i, t) for s, i, t in resA if t]
hitA = sum(1 for s, i, t in namedA if i == ident.get(t))
print('=== A 组：heads_v4 紧裁剪头图（%d 张，其中已命名 %d）===' % (len(A_paths), len(namedA)))
print('  已命名图 自身留一命中：%d/%d = %.1f%%' % (hitA, len(namedA),
      100 * hitA / max(1, len(namedA))))
if embA.size:
    print('  相似度分布：中位 %.3f ｜ P10 %.3f ｜ P90 %.3f'
          % (np.median([s for s, _, _ in resA]), np.percentile([s for s, _, _ in resA], 10),
             np.percentile([s for s, _, _ in resA], 90)))

# B 组：我用人物框上 55%% 导出的头图
B_paths = [p['head_path'] for r in FIN for p in r['persons']
           if os.path.exists(p['head_path'])]
embB = embed(B_paths)
resB = score(embB, [None] * len(B_paths))
print('\n=== B 组：我从人物框上 55%% 导出的头图（%d 张）===' % len(B_paths))
print('  相似度分布：中位 %.3f ｜ P10 %.3f ｜ P90 %.3f'
      % (np.median([s for s, _, _ in resB]), np.percentile([s for s, _, _ in resB], 10),
         np.percentile([s for s, _, _ in resB], 90)))
top1 = [i for _, i, _ in resB if i]
from collections import Counter
print('  top-1 身份分布：%s' % dict(Counter(top1)))
print('  能被检索到已命名锚点（相似度≥0.80）的比例：%.0f%%'
      % (100 * sum(1 for s, _, _ in resB if s >= 0.80) / max(1, len(resB))))

print('\n=== 结论对照 ===')
print('  A 组（紧裁剪、3× 放大、整页输入）相似度中位 %.3f' %
      np.median([s for s, _, _ in resA]) if embA.size else '  A 无数据')
print('  B 组（框上 55%、panel 输入、未放大）相似度中位 %.3f' %
      np.median([s for s, _, _ in resB]))
d = np.median([s for s, _, _ in resA]) - np.median([s for s, _, _ in resB])
print('  差距：%.3f  ← 这就是"域不匹配"的量化值' % d)
json.dump({'A_median_sim': float(np.median([s for s, _, _ in resA])) if embA.size else None,
           'B_median_sim': float(np.median([s for s, _, _ in resB])),
           'gap': float(d), 'A_named_hit': hitA, 'A_named': len(namedA)},
          io.open('data/tmp/domain_gap.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/domain_gap.json')
