# -*- coding: utf-8 -*-
"""用参考图检索相似头图：
① VLM 定位参考图上的头部（并读卡片文字核对是谁）
② 裁出头部 → 与头图库完全一致的预处理编码（SigLIP-B + EVA02）
③ 全库 3414 张按相似度排序 → 出前 30（按相似度降序）
④ 交叉验证：前 30 里有多少落在该角色台词出现的页
"""
import io
import json
import os
import sys
from collections import Counter

import numpy as np
import torch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'util'))
os.chdir(ROOT)
try:
    import stub_torchaudio  # noqa
except Exception:
    pass

REF = r'C:\Users\curre\.conda\envs\..\..\Users\curre\.copaw\workspaces\J6c4mu\media\59ec4787a867fd5620083abc.png'
REF = (sys.argv[1] if len(sys.argv) > 1 else
       r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\59ec4787a867fd5620083abc.png')
NAME = sys.argv[2] if len(sys.argv) > 2 else '明王'
if not os.path.exists(REF):
    raise SystemExit('用法：python tools/util/ref_search.py <参考图路径> [角色名]\n'
                     '（VLM 定位卡面头部 → 裁头 → 与头图库同预处理编码 → 全库排序；\n'
                     ' 注意：社媒风格参考图不可自证，结果必须人工确认，'
                     '先用 panel_match.py 做画格级自检）')
H4 = 'chars/temp/heads_v4/'
os.makedirs('data/tmp/ref_crops', exist_ok=True)

# ---------- ① VLM 定位头部 ----------
import vlm

PROMPT = """这是一张漫画人物设定卡/人物卡。请：
1. 给出卡片中**主角色的头部外接框**（含头发，不含肩膀身体），坐标用 0-1000 归一化，格式 [x,y,w,h]；
2. 如果卡片上有角色名字或文字，抄录出来。
只输出 JSON：{"head":[x,y,w,h],"text":"...","desc":"发型+发色+瞳色+配饰"}"""
txt, usage = vlm.ask_img(REF, PROMPT, max_tokens=500, temperature=0.01,
                         json_only=True)
print('VLM:', txt[:300])
print('usage:', usage)
try:
    info = json.loads(txt[txt.find('{'):txt.rfind('}') + 1])
except Exception:
    info = {'head': [250, 60, 500, 500], 'text': '', 'desc': ''}
hb = info.get('head') or [250, 60, 500, 500]

im = Image.open(REF).convert('RGB')
W, H = im.size
x, y, w, h = [float(v) for v in hb]
box = (int(x / 1000 * W), int(y / 1000 * H),
       int((x + w) / 1000 * W), int((y + h) / 1000 * H))
box = (max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3]))
print('卡片尺寸 %s，头部框（像素）%s' % ((W, H), box))
crop = im.crop(box)
crop.save('data/tmp/ref_crops/head_ref.jpg', quality=95)
# 备选裁法（防止 VLM 框错）
variants = {'vlm框': crop,
            '整张卡': im,
            '中心方': im.crop((W // 4, H // 6, W * 3 // 4, H // 6 + min(W, H) // 2)),
            '上半': im.crop((0, 0, W, H // 2))}
for k, v in variants.items():
    v.resize((224, 224), Image.BICUBIC).save('data/tmp/ref_crops/%s.jpg' % k,
                                             quality=95)

# ---------- ② 编码（与头图库一致的预处理） ----------
from transformers import AutoProcessor, SiglipModel

sig = SiglipModel.from_pretrained('google/siglip-base-patch16-224').eval()
sproc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')

import timm
from safetensors.torch import load_file
import torchvision.transforms as T
from torchvision.transforms import InterpolationMode
from timm.models.vision_transformer import resample_abs_pos_embed

TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
cfg = json.load(io.open(os.path.join(TAGGER, 'config.json'), encoding='utf-8'))
sd = load_file(os.path.join(TAGGER, 'model.safetensors'))
eva = timm.create_model(cfg['architecture'], pretrained=False,
                        num_classes=cfg['num_classes'], swiglu_mlp=True,
                        img_size=224)
try:
    sd['pos_embed'] = resample_abs_pos_embed(sd['pos_embed'], new_size=[16, 16],
                                             num_prefix_tokens=1, verbose=False)
except TypeError:
    sd['pos_embed'] = resample_abs_pos_embed(sd['pos_embed'], new_size=[16, 16],
                                             num_prefix_tokens=1)
eva.load_state_dict(sd, strict=False)
eva.eval()
pre_eva = T.Compose([T.Resize((224, 224), interpolation=InterpolationMode.BICUBIC),
                     T.ToTensor(), T.Normalize([0.5] * 3, [0.5] * 3)])


def encode(img):
    with torch.no_grad():
        inp = sproc(images=[img], return_tensors='pt')
        v = sig.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
        vs = (v / v.norm(dim=-1, keepdim=True)).numpy()[0]
        b = pre_eva(img).unsqueeze(0)
        f = eva.forward_head(eva.forward_features(b), pre_logits=True)
        ve = (f / f.norm(dim=-1, keepdim=True)).numpy()[0]
    return vs.astype('float32'), ve.astype('float32')


heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[h]] for h in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
XB, XE = norm(Xb), norm(Xe)

print('\n不同裁法的检索结果对比（前 30 的平均相似度 & 彼此重合数）：')
tops = {}
for k, v in variants.items():
    vs, ve = encode(v)
    s = (XB @ vs + XE @ ve) / 2.0          # 融合相似度归一到 1
    o = np.argsort(-s)
    tops[k] = [os.path.basename(heads[i]) for i in o[:30]]
    print('  %-6s 前30平均 %.3f  最高 %.3f  最低 %.3f'
          % (k, s[o[:30]].mean(), s[o[0]], s[o[29]]))
base = set(tops['vlm框'])
for k in variants:
    if k != 'vlm框':
        print('    与「vlm框」重合 %d/30' % len(base & set(tops[k])))

# 采用 vlm框
vs, ve = encode(variants['vlm框'])
S = (XB @ vs + XE @ ve) / 2.0
order = np.argsort(-S)
top = [(os.path.basename(heads[i]), float(S[i])) for i in order[:200]]
print('\n=== 「%s」参考图检索 top30（融合相似度，0–1）===' % NAME)
for i, (fn, s) in enumerate(top[:30], 1):
    print('  %2d. %-14s %.3f' % (i, fn, s))

# ---------- ④ 交叉验证：落在该角色台词页的比例 ----------
loc = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
pages = set(loc.get(NAME, {}).get('pages', []))
if pages:
    hit = sum(1 for fn, _ in top[:30] if int(fn.split('_')[0]) in pages)
    hit100 = sum(1 for fn, _ in top[:100] if int(fn.split('_')[0]) in pages)
    allh = sum(1 for h in heads if int(os.path.basename(h).split('_')[0]) in pages)
    print('\n交叉验证：%s 的台词出现在 %d 页，这些页上头图共 %d 张（占全库 %.0f%%）'
          % (NAME, len(pages), allh, 100 * allh / len(heads)))
    print('  top30 里落在这些页的 %d/30（%.0f%%）；top100 里 %d/100'
          % (hit, hit * 100 / 30, hit100))

json.dump({'ref': REF, 'vlm': info, 'crop_box': box,
           'top200': top, 'variants_top30': tops,
           'pages_hit_top30': hit if pages else None},
          io.open('data/char_ext/%s_ref.json' % NAME, 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
np.save('data/tmp/ref_sim.npy', S)
print('\n-> data/char_ext/%s_ref.json' % NAME)
