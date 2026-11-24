# -*- coding: utf-8 -*-
"""未知角色候选清单：属性假设 × 内聚度检验 × 排序。

每个候选 = 一组属性条件（如"胡须+老人"），
① 算它有多少张 ② 算它内部相似度（判断是不是单一角色）
   参考：四人的同人相似度中位 1.429 ／ 异人中位 1.234
③ 出卡片 30 张，你一眼就能说"这是谁 / 不是角色"
"""
import io
import json
import os
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
OUT = 'chars/未知角色候选'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
REF_SAME, REF_DIFF = 1.429, 1.234

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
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
X = np.hstack([norm(Xb), norm(Xe)])
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = os.path.basename(en['file'].replace('\\', '/'))
        if k in hidx:
            who[k] = p
pool = [x for x in json.load(io.open('data/tmp/new_char_candidates.json',
                                     encoding='utf-8')) if x not in who]


def prob(x, tag):
    return float(P[hidx[x], tidx[tag]]) if tag in tidx else 0.0


# 属性假设（可用眼睛核对的特征组合）
HYP = [
    ('A 有色皮肤者', lambda x: prob(x, 'colored_skin') >= 0.55),
    ('B 老者（胡须/老人）', lambda x: max(prob(x, 'mustache'), prob(x, 'beard'),
                                     prob(x, 'old_man')) >= 0.45),
    ('C 兽耳角色', lambda x: max(prob(x, 'animal_ears'), prob(x, 'cat_ears'),
                                 prob(x, 'fox_ears')) >= 0.35),
    ('D 戴帽子者', lambda x: max(prob(x, 'hat'), prob(x, 'hood')) >= 0.45),
    ('E 发髻/盘发', lambda x: prob(x, 'hair_bun') >= 0.45),
    ('F 马尾/辫子', lambda x: max(prob(x, 'ponytail'), prob(x, 'braid'),
                                 prob(x, 'twintails')) >= 0.45),
    ('G 和服/中式服装', lambda x: max(prob(x, 'japanese_clothes'),
                                     prob(x, 'chinese_clothes'),
                                     prob(x, 'kimono')) >= 0.45),
    ('H 眼镜/面具', lambda x: max(prob(x, 'glasses'), prob(x, 'mask'),
                                 prob(x, 'eyepatch')) >= 0.40),
    ('I 角/翅膀（非人）', lambda x: max(prob(x, 'horns'), prob(x, 'wings')) >= 0.35),
    ('J 短发男性', lambda x: prob(x, 'male_focus') >= 0.6
     and prob(x, 'short_hair') >= 0.5),
    ('K 长发（未知）', lambda x: prob(x, 'long_hair') >= 0.6
     and prob(x, 'male_focus') >= 0.5),
    ('L 拔剑/武器场景', lambda x: False),
]

rows = []
for name, fn in HYP:
    files = [x for x in pool if fn(x)]
    if len(files) < 8:
        continue
    Z = X[[hidx[x] for x in files]]
    S = Z @ Z.T
    iu = np.triu_indices(len(files), 1)
    coh = float(np.median(S[iu])) if len(files) > 1 else 0.0
    tm = P[[hidx[x] for x in files]].mean(axis=0)
    EV = ['male_focus', 'colored_skin', 'short_hair', 'long_hair', 'beard', 'mustache',
          'animal_ears', 'hat', 'hair_bun', 'ponytail', 'japanese_clothes',
          'black_hair', 'grey_hair', 'white_hair', 'blue_hair', 'closed_eyes']
    tops = sorted(((t, float(tm[tidx[t]])) for t in EV if t in tidx),
                  key=lambda z: -z[1])[:5]
    rows.append({'name': name, 'n': len(files), 'coh': coh, 'files': files,
                 'tags': tops})
rows.sort(key=lambda r: -r['n'])
print('=== 候选清单（按张数排序，含内聚度判读）===')
print('  参考：同人 %.3f / 异人 %.3f（内聚度接近同人 → 很可能是单一角色）'
      % (REF_SAME, REF_DIFF))
for r in rows:
    v = '★像单一角色' if r['coh'] >= REF_SAME * 0.96 else (
        '△可能混人' if r['coh'] >= REF_DIFF else '✗明显混人')
    print('  %-18s %4d 张  内聚 %.3f  %s' % (r['name'], r['n'], r['coh'], v))
    print('      标签：%s' % '、'.join('%s %.2f' % (t, v2) for t, v2 in r['tags']))

# 出卡片：每个候选 30 张（按内聚度中心排序取样）
for r in rows[:10]:
    files = r['files']
    Z = X[[hidx[x] for x in files]]
    cen = Z.mean(0)
    cen = cen / (np.linalg.norm(cen) + 1e-9)
    sc = sorted(((float(Z[k] @ cen), x) for k, x in enumerate(files)), reverse=True)
    step = max(1, len(sc) // 30)
    picked = sc[::step][:30]
    COLS, ROWS_N, CW, CH = 6, 5, 200, 240
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 62), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 46], fill=(40, 60, 120))
    d.text((10, 6), '未知角色候选『%s』%d 张（本页取样 30 张）' % (r['name'], r['n']),
           fill=(255, 255, 255), font=F_T)
    d.text((10, 30), '内部相似度 %.3f（同人参考 %.3f / 异人 %.3f）｜ 标签：%s'
           % (r['coh'], REF_SAME, REF_DIFF,
              '、'.join('%s %.2f' % (t, v) for t, v in r['tags'][:4])),
           fill=(220, 230, 255), font=F_S)
    for k, (s, fn) in enumerate(picked):
        x, y = (k % COLS) * CW, 62 + (k // COLS) * CH
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 14, 158))
        im.paste(t, (x + 7, y + 2))
        d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                    outline=(40, 60, 120), width=2)
        d.text((x + 7, y + 162), fn[:13], fill=(70, 70, 70), font=F_C)
        d.text((x + 7, y + 178), '群内相似 %.3f' % s, fill=(40, 60, 120), font=F_C)
    safe = r['name'].replace(' ', '').replace('（', '_').replace('）', '_')
    im.save(os.path.join(OUT, '候选_%s.jpg' % safe), quality=92)
print('\n-> %s/候选_*.jpg（%d 张候选卡）' % (OUT, min(10, len(rows))))
json.dump([{'name': r['name'], 'n': r['n'], 'coh': r['coh'],
            'tags': r['tags'], 'files': r['files']} for r in rows],
          io.open('data/tmp/char_hypotheses.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
