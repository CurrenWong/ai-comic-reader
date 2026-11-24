# -*- coding: utf-8 -*-
"""动漫专用编码器实测：WD tagger(EVA02-large) + SigLIP2-large vs SigLIP-B 基线。

在 159 个已确认样本上做留一分类，看能不能把「无限」从 71% 拉上去。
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

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
SIG2 = r'D:\hf_cache\models_local\siglip2-large-384'
torch.set_num_threads(os.cpu_count() or 8)

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[en['file'].replace('\\', '/')] = p
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
lab = [k for k in heads if k in who]
y = np.array([who[k] for k in lab])
print('已确认样本 %d' % len(y))

# ---------------- 1. WD tagger ----------------
import timm
from safetensors.torch import load_file

cfg = json.load(io.open(os.path.join(TAGGER, 'config.json'), encoding='utf-8'))
sd = load_file(os.path.join(TAGGER, 'model.safetensors'))
model = None
for kw in [{'swiglu_mlp': True}, {}]:
    try:
        m = timm.create_model(cfg['architecture'], pretrained=False,
                              num_classes=cfg['num_classes'], **kw)
        miss, unexp = m.load_state_dict(sd, strict=False)
        if not unexp and len(miss) <= 2:
            model = m
            print('tagger 装载成功 kwargs=%s missing=%s' % (kw, miss))
            break
        print('  kwargs=%s missing=%d unexp=%d' % (kw, len(miss), len(unexp)))
    except Exception as e:
        print('  kwargs=%s 失败 %s' % (kw, str(e)[:100]))
assert model is not None
model.eval()

import torchvision.transforms as T
from torchvision.transforms import InterpolationMode

pre = T.Compose([
    T.Resize((cfg['pretrained_cfg']['input_size'][1],
              cfg['pretrained_cfg']['input_size'][2]),
             interpolation=InterpolationMode.BICUBIC),
    T.ToTensor(),
    T.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
])

tags = []
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'), encoding='utf-8').read().splitlines()[1:]:
    p = r.split(',')
    tags.append((p[1], int(p[2])))          # (名字, 类别)
print('标签数 %d' % len(tags))

feats, logits_all = [], []
t0 = time.time()
with torch.no_grad():
    for i in range(0, len(lab), 8):
        batch = torch.stack([pre(Image.open(k).convert('RGB')) for k in lab[i:i + 8]])
        f = model.forward_head(model.forward_features(batch), pre_logits=True)
        lg = model.forward_head(model.forward_features(batch))
        feats.append(f.numpy())
        logits_all.append(lg.numpy())
        if i % 40 == 0:
            print('  tagger %d/%d  %.0fs' % (i, len(lab), time.time() - t0), flush=True)
FT = np.vstack(feats)
LT = np.vstack(logits_all)
np.save('data/tmp/feat_eva02_tagger.npy', FT)
np.save('data/tmp/logits_eva02_tagger.npy', LT)
json.dump(lab, io.open('data/tmp/feat_eva02_tagger.json', 'w', encoding='utf-8'),
          ensure_ascii=False)
print('tagger 特征 %s，耗时 %.0fs' % (FT.shape, time.time() - t0))

# ---------------- 2. SigLIP2-large-384 ----------------
from transformers import AutoImageProcessor, Siglip2Model

t0 = time.time()
proc = AutoImageProcessor.from_pretrained(SIG2)
s2 = Siglip2Model.from_pretrained(SIG2).eval()
E2 = []
with torch.no_grad():
    for i in range(0, len(lab), 8):
        imgs = [Image.open(k).convert('RGB') for k in lab[i:i + 8]]
        inp = proc(images=imgs, return_tensors='pt')
        v = s2.get_image_features(**inp)
        v = v / v.norm(dim=-1, keepdim=True)
        E2.append(v.numpy())
        if i % 40 == 0:
            print('  siglip2 %d/%d  %.0fs' % (i, len(lab), time.time() - t0), flush=True)
E2 = np.vstack(E2)
np.save('data/tmp/emb_siglip2large384.npy', E2)
json.dump(lab, io.open('data/tmp/emb_siglip2large384.json', 'w', encoding='utf-8'),
          ensure_ascii=False)
print('siglip2 特征 %s，耗时 %.0fs' % (E2.shape, time.time() - t0))

# ---------------- 3. 评估 ----------------
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()


def run(X, name, C=0.05):
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    pred = cross_val_predict(make_pipeline(StandardScaler(),
                                           LogisticRegression(max_iter=5000, C=C)),
                              Xn, y, cv=loo)
    acc = float((pred == y).mean())
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
    # 类中心
    pc = []
    for tr, te in loo.split(Xn):
        cen = {p: Xn[tr][y[tr] == p].mean(0) for p in PEOPLE if (y[tr] == p).any()}
        cen = {p: v / np.linalg.norm(v) for p, v in cen.items()}
        s = {p: float(Xn[te[0]] @ v) for p, v in cen.items()}
        pc.append(max(s, key=s.get))
    pca = float((np.array(pc) == y).mean())
    print('%-22s 逻辑回归 %5.1f%%  类中心 %5.1f%%   ' % (name, acc * 100, pca * 100)
          + '  '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE))
    return {'name': name, 'acc': acc, 'centroid': pca, 'per': per}


res = []
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[k]] for k in lab])
res.append(run(Xb, 'SigLIP-B/16-224(基线)'))

# tagger 特征
res.append(run(FT, 'WD-tagger(EVA02-L)'))
# tagger 标签后验（sigmoid 后取对数，稀疏但有判别力）
PT = 1 / (1 + np.exp(-LT))
PTl = np.log(PT + 1e-6)
res.append(run(PTl, 'WD-tagger 标签后验'))
# SigLIP2-large
res.append(run(E2, 'SigLIP2-L/384'))
# 融合：拼接归一化
res.append(run(np.hstack([Xb / np.linalg.norm(Xb, axis=1, keepdims=True),
                           FT / np.linalg.norm(FT, axis=1, keepdims=True)]),
                'SigLIP-B + EVA02 融合'))

json.dump(res, io.open('data/tmp/encoder_cmp.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------------- 4. 角色标签实证 ----------------
print('\n--- 角色标签命中（各类别 top5 角色标签的后验均值） ---')
ch_idx = [i for i, (n, c) in enumerate(tags) if c == 4]
PTm = PT.mean(axis=0)
top = sorted(ch_idx, key=lambda i: -PTm[i])[:15]
for i in top:
    print('   %-40s 均值后验 %.4f' % (tags[i][0], PTm[i]))
print('\n--- 各人身上最强角色标签（top6） ---')
for p in PEOPLE:
    m = y == p
    pm = PT[m].mean(axis=0)
    idxs = sorted(ch_idx, key=lambda i: -pm[i])[:6]
    print('   %s: %s' % (p, '  '.join('%s=%.3f' % (tags[i][0][:26], pm[i])
                                     for i in idxs)))
KEY = ['wuxian_(the_legend_of_luoxiaohei)', 'luo_xiaohei']
print('\n--- 关键角色标签逐人后验 ---')
for k in KEY:
    if k in [t[0] for t in tags]:
        j = [t[0] for t in tags].index(k)
        print('   %-40s %s' % (k, '  '.join('%s=%.3f' % (p, PT[y == p, j].mean())
                                           for p in PEOPLE)))
