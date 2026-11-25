# -*- coding: utf-8 -*-
"""参考图检索的可靠性验证 + 自动选最佳裁剪。
① 自动搜索裁剪（VLM 框周围 9 种缩放/偏移），按"top30 平均相似度"选最优
② 验证 top30 是不是"同一类人"：互相之间的平均相似度（对比四人同人参考 0.715）
③ 验证是否被四人的其它角色吸走：top30 里四分类器判定分布
④ 台词页交叉核对（明王 17 页 / 69 张，随机期望 0.6 张）
"""
import io
import json
import os
import sys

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

REF = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\59ec4787a867fd5620083abc.png'
NAME = '明王'
H4 = 'chars/temp/heads_v4/'

from transformers import AutoProcessor, SiglipModel
import timm
from safetensors.torch import load_file
import torchvision.transforms as T
from torchvision.transforms import InterpolationMode
from timm.models.vision_transformer import resample_abs_pos_embed

sig = SiglipModel.from_pretrained('google/siglip-base-patch16-224').eval()
sproc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
cfg = json.load(io.open(os.path.join(TAGGER, 'config.json'), encoding='utf-8'))
sd = load_file(os.path.join(TAGGER, 'model.safetensors'))
eva = timm.create_model(cfg['architecture'], pretrained=False,
                        num_classes=cfg['num_classes'], swiglu_mlp=True, img_size=224)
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
        f = eva.forward_head(eva.forward_features(pre_eva(img).unsqueeze(0)),
                             pre_logits=True)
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
XF = np.hstack([XB, XE])

im = Image.open(REF).convert('RGB')
W, H = im.size
info = json.load(io.open('data/char_ext/%s_ref.json' % NAME, encoding='utf-8'))
hb = info['vlm']['head']
x, y, w, h = [float(v) for v in hb]
cx, cy = (x + w / 2) / 1000 * W, (y + h / 2) / 1000 * H
base = max(w / 1000 * W, h / 1000 * H)

print('=== ① 自动搜索裁剪（围绕 VLM 框中心，9 种缩放/偏移）===')
best = None
for sc in (0.7, 0.85, 1.0):
    for dy in (-0.15, 0.0, 0.15):
        side = base * sc
        cy2 = min(max(cy + dy * side, side / 2), H - side / 2)
        cx2 = min(max(cx, side / 2), W - side / 2)
        box = (int(cx2 - side / 2), int(cy2 - side / 2),
               int(cx2 + side / 2), int(cy2 + side / 2))
        crop = im.crop(box)
        vs, ve = encode(crop)
        s = (XB @ vs + XE @ ve) / 2.0
        top = s[np.argsort(-s)[:30]]
        sc_mean = float(top.mean())
        print('  缩放 %.2f 位移 %+.2f  box=%s  前30均 %.3f  最高 %.3f'
              % (sc, dy, box, sc_mean, float(top[0])))
        if best is None or sc_mean > best[0]:
            best = (sc_mean, box, crop.copy())
sc_mean, box, crop = best
crop.save('data/tmp/ref_crops/best_head.jpg', quality=95)
print('  → 采用 box=%s（前30均 %.3f）' % (box, sc_mean))

vs, ve = encode(crop)
S = (XB @ vs + XE @ ve) / 2.0
order = np.argsort(-S)
top30 = [int(i) for i in order[:30]]
top200 = [(os.path.basename(heads[i]), float(S[i])) for i in order[:200]]

# ---------- ② top30 内部是否"抱团" ----------
Z = XF[top30]
Sz = Z @ Z.T
iu = np.triu_indices(30, 1)
print('\n=== ② top30 内部平均相似度（融合空间，归一到 1）===')
print('  top30 互相平均 %.3f  ｜ 参考：四人的同人相似度约 0.715（1.429/2）'
      % float(Sz[iu].mean() / 2))
Zb = XF[order[:200]]
Sb = Zb @ Zb.T
iub = np.triu_indices(200, 1)
print('  top200 互相平均 %.3f' % float(Sb[iub].mean() / 2))

# ---------- ③ 四分类器怎么看这 30 张 ----------
pred4 = np.load('data/tmp/pred_fused.npy')
conf4 = np.load('data/tmp/pred_conf.npy')
from collections import Counter
c4 = Counter(str(pred4[i]) for i in top30)
print('\n=== ③ 四分类器对这 30 张的判定（若全被判成某人，说明与角色相似）===')
print('  %s' % dict(c4))
print('  平均置信 %.2f' % float(np.mean([conf4[i] for i in top30])))

# ---------- ④ 台词页交叉核对 ----------
loc = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
pages = set(loc.get(NAME, {}).get('pages', []))
allh = sum(1 for h in heads if int(os.path.basename(h).split('_')[0]) in pages)
print('\n=== ④ 台词页交叉核对 ===')
print('  %s 台词出现在 %d 页，这些页上头图 %d 张（占 %.1f%%）'
      % (NAME, len(pages), allh, 100 * allh / len(heads)))
for K in (30, 100, 200):
    hit = sum(1 for i in order[:K] if int(os.path.basename(heads[i]).split('_')[0]) in pages)
    exp = K * allh / len(heads)
    print('  top%-4d 命中 %2d 张（随机期望 %.1f）%s'
          % (K, hit, exp, '← 明显富集' if hit > exp * 2.5 else
             '（与随机无差别）' if hit <= exp * 1.5 else ''))

# ---------- 出图 ----------
from PIL import ImageDraw, ImageFont
OUT = 'chars/新角色'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
COLS, ROWS_N, CW, CH = 6, 5, 210, 258
im2 = Image.new('RGB', (COLS * CW + 260, ROWS_N * CH + 76), (255, 255, 255))
d = ImageDraw.Draw(im2)
d.rectangle([0, 0, COLS * CW + 260, 52], fill=(30, 60, 110))
d.text((10, 6), '「%s」参考图检索 top30（按融合相似度降序）' % NAME,
       fill=(255, 255, 255), font=F_T)
d.text((10, 28), '参考图 → 自动裁头部 → 与头图库同预处理编码 ｜ '
       '卡面文字：「又来了，烦人。明王大人。」｜ 外貌：红棕长发/高束发髻/黄绿竖瞳/额间朱砂痣/金色长条耳坠',
       fill=(205, 225, 250), font=F_S)
# 左上放参考裁剪
t = crop.copy()
t.thumbnail((230, 230))
im2.paste(t, (6, 60))
d.rectangle([6, 60, 6 + t.width, 60 + t.height], outline=(200, 40, 40), width=3)
d.text((6, 296), '← 检索用的头部裁剪', fill=(200, 40, 40), font=F_S)
for k, i in enumerate(top30):
    col, row = k % COLS, k // COLS
    x0, y0 = 250 + col * CW, 60 + row * CH
    t = Image.open(heads[i]).convert('RGB')
    t.thumbnail((CW - 16, 176))
    im2.paste(t, (x0 + 8, y0 + 2))
    d.rectangle([x0 + 8, y0 + 2, x0 + 8 + t.width, y0 + 2 + t.height],
                outline=(60, 100, 160), width=2)
    d.text((x0 + 8, y0 + 182), '%d. %s' % (k + 1, os.path.basename(heads[i])),
           fill=(50, 50, 50), font=F_C)
    d.text((x0 + 8, y0 + 198), '相似度 %.3f  四分类:%s %.2f'
           % (S[i], str(pred4[i]), conf4[i]), fill=(90, 90, 90), font=F_C)
    pg = os.path.basename(heads[i]).split('_')[0]
    mark = '★明王台词页' if int(pg) in pages else ''
    d.text((x0 + 8, y0 + 214), 'p%s %s' % (pg, mark),
           fill=(200, 40, 40) if mark else (150, 150, 150), font=F_C)
im2.save(os.path.join(OUT, '%s_参考图检索_top30.jpg' % NAME), quality=92)
print('\n-> %s/%s_参考图检索_top30.jpg' % (OUT, NAME))
json.dump({'best_box': box, 'top200': top200, 'top30_cohesion': float(Sz[iu].mean() / 2),
           'pred4': dict(c4)},
          io.open('data/char_ext/%s_ref2.json' % NAME, 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
