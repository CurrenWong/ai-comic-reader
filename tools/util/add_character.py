# -*- coding: utf-8 -*-
"""新角色扩样工具：给名字 + 若干种子图 → 训练新类 → 输出候选清单与卡片。

用法：
  python tools/util/add_character.py --name 老者 --files 0504_4_2.jpg,0590_2_1.jpg,...
  python tools/util/add_character.py --name 老者 --from-mode 3 --n 12   # 从模式里随机取 12 张试跑
产出：
  chars/新角色/<名字>_候选_第N页.jpg   ← 按置信度排序的候选，人工勾选
  data/char_ext/<名字>.json            ← 种子 + 候选 + 统计
自检：
  ① 种子留一：若种子里混了不同的人，这个数会明显低（<85% 要警惕）
  ② 对四人的误伤率
"""
import argparse
import io
import json
import os
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
H4 = 'chars/temp/heads_v4/'
PEOPLE = list(json.load(io.open('data/truth_final.json',
                               encoding='utf-8'))['person'].keys())
# ↑ 动态取已入表角色（含后来加入的明王等），否则新角色的误伤统计会把明王当"未知名"
BG_N = 60

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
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
# 加固：头图库里有、但某个缓存里没有的（如新补切/新加入的头）→ 跳过而不是崩
_miss = [h for h in heads if h not in idx or h not in eidx]
if _miss:
    print('⚠️ %d 个头图缺嵌入，已跳过：%s'
          % (len(_miss), [os.path.basename(x) for x in _miss[:3]]))
    heads = [h for h in heads if h in idx and h in eidx]
    hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
    Xb = np.array([e[idx[h]] for h in heads])
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(Xb), norm(Xe)])
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = os.path.basename(en['file'].replace('\\', '/'))
        if k in hidx:
            who[k] = p
_poolp = 'data/tmp/new_char_candidates.json'
if not os.path.exists(_poolp):
    raise SystemExit(
        '缺少候选池 %s（未标注头图候选清单）。\n'
        '它属于在用数据，若被清理过请从 _trash/ 取回，或由 tools/util/priority_rank.py\n'
        '（已归档在 tools/scratch/）重建。' % _poolp)
pool_files = [x for x in json.load(io.open(_poolp, encoding='utf-8'))
              if x not in who]
pool = [hidx[x] for x in pool_files]

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True)
ap.add_argument('--files', default='')
ap.add_argument('--from-mode', type=int, default=0)
ap.add_argument('--n', type=int, default=12)
ap.add_argument('--seed-file', default='')
a = ap.parse_args()

if a.seed_file:
    files = [x.strip() for x in io.open(a.seed_file, encoding='utf-8').read().split(',')
             if x.strip()]
elif a.from_mode:
    modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
    files = modes[a.from_mode - 1]['files'][:a.n]
else:
    files = [x.strip() for x in a.files.split(',') if x.strip()]
files = [os.path.basename(x) for x in files]
missing = [x for x in files if x not in hidx]
if missing:
    print('⚠ 找不到这些文件:', missing[:5])
files = [x for x in files if x in hidx]
seeds = [hidx[x] for x in files]
print('「%s」种子 %d 张' % (a.name, len(seeds)))

others = [i for p in PEOPLE for i in lab_i] if False else \
    [hidx[k] for k in who]
others = [hidx[k] for k in who]
S = X[seeds]
sim = np.max(X[pool] @ S.T, axis=1)
bg = [pool[k] for k in np.argsort(sim)[:BG_N]]


def fit(tr_idx, ytr, bal=True):
    clf = make_pipeline(StandardScaler(),
                        LogisticRegression(max_iter=5000, C=0.05,
                                           class_weight='balanced' if bal else None))
    clf.fit(X[tr_idx], ytr)
    return clf


tr = seeds + others + bg
ytr = [a.name] * len(seeds) + [who[os.path.basename(heads[i])] for i in others] \
    + ['背景'] * len(bg)
clf = fit(tr, ytr)

# ① 种子留一自检
loo = LeaveOneOut()
p_true = []
for k in range(len(seeds)):
    sub_s = [seeds[j] for j in range(len(seeds)) if j != k]
    tr2 = sub_s + others + bg
    y2 = [a.name] * len(sub_s) + [who[os.path.basename(heads[i])] for i in others] \
        + ['背景'] * len(bg)
    c2 = fit(tr2, y2)
    p_true.append(c2.predict(X[[seeds[k]]])[0] == a.name)
loo_acc = float(np.mean(p_true))
# ② 对四人的误伤
fp = float((clf.predict(X[others]) == a.name).mean())
print('自检 ① 种子留一（种子是否同一人）：%.0f%% %s'
      % (loo_acc * 100, '✓ 看起来是同一个人' if loo_acc >= 0.85 else '⚠ 种子里可能混了别人'))
print('自检 ② 对四人已确认样本的误伤：%.1f%%' % (fp * 100))

# 扩样
pr = clf.predict(X[pool])
prob = clf.predict_proba(X[pool])
cls = list(clf.classes_)
pi_new = cls.index(a.name)
sel = [(prob[i, pi_new], pool_files[i]) for i in range(len(pool)) if pr[i] == a.name]
sel.sort(reverse=True)
print('扩样：未知池里判为「%s」的 %d 张（未知池共 %d 张）'
      % (a.name, len(sel), len(pool)))

# 出卡片
OUT = 'chars/新角色'
os.makedirs(OUT, exist_ok=True)
os.makedirs('data/char_ext', exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
COLS, ROWS_N, CW, CH = 12, 6, 130, 148
PER = COLS * ROWS_N
picked = sel[:PER * 6]
for page in range(0, len(picked), PER):
    chunk = picked[page:page + PER]
    rows_n = (len(chunk) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, rows_n * (CH + 18) + 56), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 42], fill=(20, 80, 60))
    d.text((8, 5), '新角色「%s」扩样候选 第 %d 页 ｜ 本页 %d 张（共 %d）｜ '
           '种子留一 %.0f%%'
           % (a.name, page // PER + 1, len(chunk), len(sel), loo_acc * 100),
           fill=(255, 255, 255), font=F_T)
    d.text((8, 26), '按置信度从高到低 ｜ 请勾出属于「%s」的，剔掉不属于的'
           % a.name, fill=(210, 240, 225), font=F_C)
    for j, (p_, fn) in enumerate(chunk):
        x, y = (j % COLS) * CW, 56 + (j // COLS) * (CH + 18)
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 6, CH - 6))
        im.paste(t, (x + 3, y + 1))
        d.rectangle([x + 3, y + 1, x + 3 + t.width, y + 1 + t.height],
                    outline=(20, 80, 60), width=1)
        d.text((x + 3, y + CH - 2), '%s %.2f' % (fn[:9], p_), fill=(70, 70, 70),
               font=F_C)
    im.save(os.path.join(OUT, '%s_候选_第%d页.jpg' % (a.name, page // PER + 1)),
            quality=88)
json.dump({'name': a.name, 'seeds': files, 'loo_acc': loo_acc, 'fp': fp,
           'candidates': [fn for _, fn in sel],
           'n_pool': len(pool)},
          io.open('data/char_ext/%s.json' % a.name, 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> chars/新角色/%s_候选_第*.jpg（%d 页）'
      % (a.name, max(1, (len(picked) + PER - 1) // PER)))
