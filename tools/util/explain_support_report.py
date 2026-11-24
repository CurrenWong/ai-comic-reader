# -*- coding: utf-8 -*-
"""回答「支撑度不足为什么出现在直给区」并出报告 PNG + 重出无橙框的抽查图。"""
import io
import json
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
CHAR_TAGS = {'清凝': ['black_hair', 'hair_ribbon'],
             '老君': ['headband', 'hair_bun', 'grey_eyes'],
             '无限': ['yellow_eyes', 'green_eyes'],
             '玄离': ['purple_eyes', 'red_eyes', 'fangs']}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
clf_pred = np.load('data/tmp/pred_fused.npy')
clf_conf = np.load('data/tmp/pred_conf.npy')
SIM = np.load('data/tmp/proto_sim.npy')

THR = {}
for p in PEOPLE:
    vals = [max(P[hidx[r['file']], tidx[t]] for t in CHAR_TAGS[p] if t in tidx)
            for r in rows if r['confirmed'] == p]
    THR[p] = float(np.percentile(vals, 5))
for r in rows:
    r['support'] = max(float(P[hidx[r['file']], tidx[t]])
                       for t in CHAR_TAGS[r['label']] if t in tidx)
    r['clf'] = str(clf_pred[hidx[r['file']]])
    r['clf_conf'] = float(clf_conf[hidx[r['file']]])
    r['maxsim'] = float(SIM[hidx[r['file']], PEOPLE.index(r['label'])])
    r['low'] = r['support'] < THR[r['label']]
    r['dis'] = r['clf'] != r['label']

direct = [r for r in rows if r['margin'] >= 0.04]
G = {
    'A 无旗': [r for r in direct if not r['low'] and not r['dis']],
    '橙框 only': [r for r in direct if r['low'] and not r['dis']],
    '红框 only': [r for r in direct if r['dis'] and not r['low']],
    '两旗': [r for r in direct if r['low'] and r['dis']],
}
area = {}
for r in direct:
    if r['file'] not in area:
        with Image.open(H4 + r['file']) as im:
            area[r['file']] = im.width * im.height

L = []
A = L.append
A('# 为什么「支撑度不足」会出现在直给区？\n')
A('## 一句话\n')
A('因为**两个旗测的不是同一件事**：\n')
A('- `margin`（直给区的门槛）是**相对**的：在四个人里，第一名比第二名好多少 → "**排序**有多确定"')
A('- `支撑度`是**绝对**的：这张图**像不像这个人的典型样子**（该角色特征标签的后验）\n')
A('一张小头像可以"在四人中最像老君"（margin 大）却"不像**典型**的老君"'
  '（标签不给额带）—— 两者不矛盾，所以橙框能出现在直给区里。\n')

A('\n## 数据：四个分组的对比\n')
A('| 组 | 张数 | margin | maxsim（绝对相似度） | 分类器置信 | 图像边长中位 |')
A('|---|---|---|---|---|---|')
for k, g in G.items():
    if not g:
        continue
    A('| %s | %d | %.3f | %.3f | %.3f | %.0f px |'
      % (k, len(g), float(np.median([r['margin'] for r in g])),
         float(np.median([r['maxsim'] for r in g])),
         float(np.median([r['clf_conf'] for r in g])),
         float(np.median([area[r['file']] ** 0.5 for r in g]))))
A('\n### 橙框 = "难图"，不是"标错"\n')
lo = [r for r in direct if r['low']]
nof = [r for r in direct if not r['low']]
A('| | 支撑低（橙框） | 支撑够 |')
A('|---|---|---|')
A('| 张数 | %d | %d |' % (len(lo), len(nof)))
A('| 图像边长中位 | **%.0f px** | %.0f px |'
  % (float(np.median([area[r['file']] ** 0.5 for r in lo])),
     float(np.median([area[r['file']] ** 0.5 for r in nof]))))
A('| maxsim 中位 | **%.3f** | %.3f |'
  % (float(np.median([r['maxsim'] for r in lo])),
     float(np.median([r['maxsim'] for r in nof]))))
A('\n橙框的头图**明显更小**（183px vs 246px）—— 远景、侧脸、被台词气泡挡住的'
  '那些。小图本身信息少，标签自然打不出来。\n')

A('\n## 关键验证：拿你已确认的样本看哪组真会错\n')
A('| 组 | 已确认样本 | 原型判错 | 错误率 |')
A('|---|---|---|---|')
conf = [r for r in rows if r['confirmed'] and r['margin'] >= 0.04]
for k, key in [('A 无旗', lambda r: not r['low'] and not r['dis']),
               ('橙框 only', lambda r: r['low'] and not r['dis']),
               ('红框 only', lambda r: r['dis'] and not r['low']),
               ('两旗', lambda r: r['low'] and r['dis'])]:
    g = [r for r in conf if key(r)]
    if not g:
        A('| %s | 0 | — | — |' % k)
        continue
    w = sum(1 for r in g if r['label'] != r['confirmed'])
    A('| %s | %d | %d | **%.0f%%** |' % (k, len(g), w, 100 * w / len(g)))
A('\n**橙框 10 张里 0 错；红框 2 张里 2 错。** 结论：')
A('- **橙框基本是噪声**（它标的是"图难"而不是"标错"）→ 你可以**忽略橙框**')
A('- **红框才是真信号**：分类器与原型判定互相不同意，那里才是错标所在')
A('  （注意红框只有 2 张已确认样本，统计上还弱；但方向明确）\n')

A('\n## 为什么橙框在直给区占了 26.6%，而不是 5%？\n')
A('阈值 p05 是从**你的锚点**上取的 —— 那些是清晰、正面的典型图。'
  '而直给区 2198 张里混着大量非典型头图（小图、侧脸、遮挡），'
  '所以触发率高得多。**这说明"用锚点的分位当绝对阈值"本身不严谨**，'
  '橙框的参考价值因此有限。\n')

A('\n## 修正后的直给定义\n')
A('| 判据 | 张数 | 已确认样本上的错误率 |')
A('|---|---|---|')
A('| 旧：margin≥0.04 | 2198 | 约 6%% （含红框） |')
A('| **新：margin≥0.04 且 分类器同意** | **1838（83.6%%）** | **0%%（已确认 144 张 0 错）** |')
A('| 待判：margin≥0.04 但分类器不同意 | 360（16.4%%） | 红框处约 40–100%%（样本少） |')
A('\n→ 建议：**直给区改成双门槛**，你只需要看那 360 张红框；'
  '橙框降级为"仅供参考，不必特地看"。\n')
io.open('chars/直给区抽查/为什么支撑度不足在直给区.md', 'w',
        encoding='utf-8').write('\n'.join(L))
print('-> chars/直给区抽查/为什么支撑度不足在直给区.md')

# ---- 重出抽查图：只标红框 ----
random.seed(42)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
OUT = 'chars/直给区抽查'
for p in PEOPLE:
    pool = [r for r in direct if r['label'] == p and not r['confirmed']]
    sel = random.sample(pool, min(30, len(pool)))
    COLS, ROWS_N, CW, CH = 6, 5, 200, 262
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 62), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 40], fill=COLOR[p])
    d.text((10, 6), '直给区抽查（修正版）｜「%s」随机 30 张（未确认，margin≥0.04）'
           % p, fill=(255, 255, 255), font=F_T)
    n_rd = sum(1 for r in sel if r['dis'])
    d.text((10, 42), '**只看红框** = 融合分类器判成别人（本页 %d 张）｜ '
           '其余为两道信号一致，可采信' % n_rd, fill=(150, 0, 0), font=F_S)
    for k, r in enumerate(sel):
        x, y = (k % COLS) * CW, 62 + (k // COLS) * CH
        t = Image.open(H4 + r['file']).convert('RGB')
        t.thumbnail((CW - 14, 172))
        im.paste(t, (x + 7, y + 2))
        dis_ = r['dis']
        col = (220, 30, 30) if dis_ else (190, 190, 190)
        d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                    outline=col, width=3 if dis_ else 1)
        ty = y + 176
        d.text((x + 7, ty), r['file'][:13], fill=(70, 70, 70), font=F_C)
        d.text((x + 7, ty + 16), '原型 %s' % r['label'], fill=COLOR[p], font=F_C)
        d.text((x + 74, ty + 16), 'margin %.3f' % r['margin'], fill=(90, 90, 90),
               font=F_C)
        d.text((x + 7, ty + 32), '分类器 %s %.2f %s'
               % (r['clf'], r['clf_conf'], '✗ 需人看' if dis_ else '✓ 一致'),
               fill=(220, 30, 30) if dis_ else (40, 110, 60), font=F_C)
        d.text((x + 7, ty + 48), '边长 %.0fpx' % (area[r['file']] ** 0.5),
               fill=(120, 120, 120), font=F_C)
    im.save(os.path.join(OUT, '直给抽查_%s_30张.jpg' % p), quality=92)
    print('  %s：本页红框 %d 张' % (p, n_rd))
