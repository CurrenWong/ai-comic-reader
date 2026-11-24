# -*- coding: utf-8 -*-
"""追两条线：
A) 头图是否整体偏色（tagger 打 blue_skin 0.62）→ 若有，去色/白平衡后嵌入是否更好
B) 换更快的 tagger（swinv2-tagger，256px）精度是否接近 eva02-large
"""
import io
import json
import os
import sys
import time
import urllib.request

import numpy as np
import torch
from PIL import Image, ImageStat

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
try:
    import stub_torchaudio  # noqa
except Exception:
    pass

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
torch.set_num_threads(os.cpu_count() or 8)

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[en['file'].replace('\\', '/')] = p
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
lab = [k for k in heads if k in who]
y = np.array([who[k] for k in lab])

# ---------- A1. 像素统计 ----------
print('=== A1. 头图像素统计 ===')
samp = lab[:60] + heads[::200][:60]
ms = []
for k in samp:
    im = Image.open(k).convert('RGB')
    a = np.asarray(im).astype('float32')
    m = a.reshape(-1, 3).mean(0)
    sat = (a.max(2) - a.min(2)).mean()
    ms.append([m[0], m[1], m[2], sat])
ms = np.array(ms)
print('  样本 %d 张' % len(samp))
print('  RGB 均值 = (%.1f, %.1f, %.1f)   饱和度均值 %.1f' % (ms[:, 0].mean(),
      ms[:, 1].mean(), ms[:, 2].mean(), ms[:, 3].mean()))
print('  B-R 平均 = %+.1f（B 偏冷=偏蓝）' % (ms[:, 2].mean() - ms[:, 0].mean()))
print('  逐张 B-R 分布: p10 %.1f  中位 %.1f  p90 %.1f'
      % tuple(np.percentile(ms[:, 2] - ms[:, 0], [10, 50, 90])))

# ---------- A2. 去色/白平衡后嵌入（SigLIP-B，最快） ----------
from transformers import AutoImageProcessor, SiglipModel

SB = r'D:\hf_cache\hub\models--google--siglip-base-patch16-224\snapshots'
sbdir = glob_snap = None
for d in os.listdir(SB):
    sbdir = os.path.join(SB, d)
print('\n=== A2. SigLIP-B + 预处理变体 ===')
proc = AutoImageProcessor.from_pretrained(sbdir)
model = SiglipModel.from_pretrained(sbdir).eval()


def variants(img):
    out = {'原图': img}
    out['灰度'] = img.convert('L').convert('RGB')
    a = np.asarray(img).astype('float32')
    m = a.reshape(-1, 3).mean(0)
    out['白平衡'] = Image.fromarray(
        np.clip(a * (m.mean() / (m + 1e-6)), 0, 255).astype('uint8'))
    z = (a - a.mean()) / (a.std() + 1e-6) * 60 + 128
    out['标准化'] = Image.fromarray(np.clip(z, 0, 255).astype('uint8'))
    return out


VAR = ['原图', '灰度', '白平衡', '标准化']
EMB = {}
t0 = time.time()
for v in VAR:
    E = []
    with torch.no_grad():
        for i in range(0, len(lab), 16):
            ims = [variants(Image.open(k).convert('RGB'))[v] for k in lab[i:i + 16]]
            inp = proc(images=ims, return_tensors='pt')
            o = model.get_image_features(**inp)
            if not torch.is_tensor(o):
                o = o.pooler_output if hasattr(o, 'pooler_output') else o[0]
            E.append((o / o.norm(dim=-1, keepdim=True)).numpy())
    EMB[v] = np.vstack(E)
    print('  %s 完成 %.0fs' % (v, time.time() - t0), flush=True)
np.savez('data/tmp/emb_siglipB_variants.npz', **EMB)

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()


def run(X, name):
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    pred = cross_val_predict(make_pipeline(StandardScaler(),
                                           LogisticRegression(max_iter=5000, C=0.05)),
                              Xn, y, cv=loo)
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
    print('  %-16s 逻辑回归 %5.1f%%  ' % (name, (pred == y).mean() * 100)
          + ' '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE))
    return (pred == y).mean(), per


for v in VAR:
    run(EMB[v], 'SigLIP-B ' + v)

# ---------- B. 更快的 swinv2 tagger ----------
print('\n=== B. 下载并测试 swinv2-tagger-v3（256px，快） ===')
D = r'D:\hf_cache\models_local\wd-swinv2-tagger-v3'
os.makedirs(D, exist_ok=True)
for f in ['config.json', 'selected_tags.csv', 'model.safetensors']:
    out = os.path.join(D, f)
    if os.path.exists(out) and os.path.getsize(out) > 0:
        print('   已存在', f)
        continue
    url = 'https://huggingface.co/SmilingWolf/wd-swinv2-tagger-v3/resolve/main/' + f
    try:
        t = time.time()
        urllib.request.urlretrieve(url, out)
        print('   OK %s %.1f MB %.0fs' % (f, os.path.getsize(out) / 1048576,
                                          time.time() - t))
    except Exception as e:
        print('   FAIL %s %s' % (f, str(e)[:80]))
if os.path.exists(os.path.join(D, 'model.safetensors')):
    import timm
    from safetensors.torch import load_file
    cfg = json.load(io.open(os.path.join(D, 'config.json'), encoding='utf-8'))
    sd = load_file(os.path.join(D, 'model.safetensors'))
    sw = None
    for kw in [{'swiglu_mlp': True}, {}]:
        try:
            m = timm.create_model(cfg['architecture'], pretrained=False,
                                  num_classes=cfg['num_classes'], **kw)
            miss, unexp = m.load_state_dict(sd, strict=False)
            if not unexp and len(miss) <= 2:
                sw = m
                print('   swinv2 装载成功 kwargs=%s' % kw)
                break
        except Exception as e:
            print('   kwargs=%s 失败 %s' % (kw, str(e)[:80]))
    if sw is not None:
        sw.eval()
        import torchvision.transforms as T
        from torchvision.transforms import InterpolationMode
        pre = T.Compose([T.Resize((256, 256), interpolation=InterpolationMode.BICUBIC),
                         T.ToTensor(), T.Normalize([0.5] * 3, [0.5] * 3)])
        F, t0 = [], time.time()
        with torch.no_grad():
            for i in range(0, len(lab), 16):
                b = torch.stack([pre(Image.open(k).convert('RGB'))
                                 for k in lab[i:i + 16]])
                F.append(sw.forward_head(sw.forward_features(b), pre_logits=True).numpy())
                if i % 64 == 0:
                    print('     swinv2 %d/%d %.0fs' % (i, len(lab), time.time() - t0),
                          flush=True)
        F = np.vstack(F)
        np.save('data/tmp/feat_swinv2_tagger.npy', F)
        print('   swinv2 特征 %s，总耗时 %.0fs（eva02 是 2035s）' % (F.shape,
                                                                 time.time() - t0))
        run(F, 'swinv2-tagger')
