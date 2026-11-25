# -*- coding: utf-8 -*-
"""给直给区抽查加第二道信号：融合分类器与原型判定是否一致。

两道独立信号：
  A 原型最近邻 + margin（已用）
  B SigLIP-B⊕EVA02 融合分类器（159 样本留一 98.7%）
两法分歧的格子 = 最该人眼看的地方。并据此估算直给区错误率。
"""
import io
import json
import os
import random
from collections import Counter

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

# 信号 B：融合分类器（已存）
clf_pred = np.load('data/tmp/pred_fused.npy')
clf_conf = np.load('data/tmp/pred_conf.npy')
for r in rows:
    r['clf'] = str(clf_pred[hidx[r['file']]])
    r['clf_conf'] = round(float(clf_conf[hidx[r['file']]]), 3)

# 阈值：各角色支撑度 p20
THR = {}
for p in PEOPLE:
    vals = [max(float(P[hidx[r['file']], tidx[t]]) for t in CHAR_TAGS[p] if t in tidx)
            for r in rows if r['confirmed'] == p]
    THR[p] = float(np.percentile(vals, 5))
# 每行按它自己的判定算支撑度
for r in rows:
    r['support'] = max(float(P[hidx[r['file']], tidx[t]])
                       for t in CHAR_TAGS[r['label']] if t in tidx)

# ---- 直给区：两法一致率 ----
direct = [r for r in rows if r['margin'] >= 0.04]
agree = [r for r in direct if r['clf'] == r['label']]
dis = [r for r in direct if r['clf'] != r['label']]
print('直给区 %d 张：原型判定 vs 融合分类器' % len(direct))
print('  一致 %d（%.1f%%），分歧 %d（%.1f%%）'
      % (len(agree), 100 * len(agree) / len(direct), len(dis),
         100 * len(dis) / len(direct)))
# 分歧里分类器把握大的（说明原型可能错）
strong_dis = [r for r in dis if r['clf_conf'] >= 0.8]
print('  分歧中分类器置信≥0.8 的：%d 张（这些最可能是原型判错）' % len(strong_dis))
weak_sup = [r for r in direct if r.get('support') is not None
            and r['support'] < THR[r['label']]]
print('  支撑度不足的：%d 张（%.1f%%）'
      % (len(weak_sup), 100 * len(weak_sup) / len(direct)))
both = [r for r in direct if (r['clf'] != r['label'])
        or (r.get('support') is not None and r['support'] < THR[r['label']])]
print('  两道信号任一告警：%d 张（%.1f%%）→ 这些是要看的最小集合'
      % (len(both), 100 * len(both) / len(direct)))
# 错误率估算：只有分类器一致 + 支撑度够 的那部分，估计可靠性更高
clean = [r for r in direct if r['clf'] == r['label'] and
         (r.get('support') is None or r['support'] >= THR[r['label']])]
conf_ok = [r for r in rows if r['confirmed']]
print('\n已确认真值上自检（159 张里落在直给区且两信号都通过的）：')
sub = [r for r in conf_ok if r['margin'] >= 0.04 and r['clf'] == r['confirmed']]
print('  %d 张，其中原型判定=真值 %d 张（%.1f%%）'
      % (len(sub), sum(1 for r in sub if r['label'] == r['confirmed']),
         100 * sum(1 for r in sub if r['label'] == r['confirmed']) / max(1, len(sub))))

json.dump({'direct': len(direct), 'agree': len(agree), 'disagree': len(dis),
           'weak_support': len(weak_sup), 'any_flag': len(both),
           'disagree_files': [r['file'] for r in dis]},
          io.open('data/tmp/dual_signal.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---- 用已确认样本估计两组的错误率，再外推到直给区 ----
conf_direct = [r for r in rows if r['confirmed'] and r['margin'] >= 0.04]
grpA = [r for r in conf_direct if r['clf'] == r['label'] and r['support'] >= THR[r['label']]]
grpB = [r for r in conf_direct if not (r['clf'] == r['label'] and r['support'] >= THR[r['label']])]
a_err = 1 - sum(1 for r in grpA if r['label'] == r['confirmed']) / max(1, len(grpA))
b_err = 1 - sum(1 for r in grpB if r['label'] == r['confirmed']) / max(1, len(grpB))
shareA = (len(direct) - len(both)) / len(direct)
shareB = len(both) / len(direct)
est = shareA * a_err + shareB * b_err
print('\n=== 错误率估计（用已确认样本标定，再外推） ===')
print('  A 组（无旗，占直给区 %.0f%%）：已确认 %d 张，错 %d → 错误率 %.1f%%'
      % (shareA * 100, len(grpA), round(a_err * len(grpA)), a_err * 100))
print('  B 组（有旗，占直给区 %.0f%%）：已确认 %d 张，错 %d → 错误率 %.1f%%'
      % (shareB * 100, len(grpB), round(b_err * len(grpB)), b_err * 100))
print('  → 直给区整体估计错误率 **%.1f%%**（约 %d 张需要改）'
      % (est * 100, round(est * len(direct))))
json.dump({'est_err': est, 'A_err': a_err, 'B_err': b_err,
           'A_n': len(grpA), 'B_n': len(grpB)},
          io.open('data/tmp/error_estimate.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---- 重出 4 张抽查卡：橙框=支撑度不足，红框=分类器不同意 ----
random.seed(42)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
OUT = 'chars/直给区抽查'
os.makedirs(OUT, exist_ok=True)
for p in PEOPLE:
    pool = [r for r in direct if r['label'] == p and not r['confirmed']]
    sel = random.sample(pool, min(30, len(pool)))
    COLS, ROWS_N, CW, CH = 6, 5, 200, 262
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 62), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 40], fill=COLOR[p])
    d.text((10, 6), '直给区抽查 ｜「%s」随机 30 张（未确认，margin≥0.04）' % p,
           fill=(255, 255, 255), font=F_T)
    d.text((10, 42), '橙框=标签支撑度<%.2f（该角色 p05）｜红框=融合分类器判成别人 ｜'
           '每格：文件名/margin/支撑度/分类器判定' % THR[p], fill=(150, 0, 0), font=F_S)
    n_or = n_rd = 0
    for k, r in enumerate(sel):
        x, y = (k % COLS) * CW, 62 + (k // COLS) * CH
        t = Image.open(H4 + r['file']).convert('RGB')
        t.thumbnail((CW - 14, 172))
        im.paste(t, (x + 7, y + 2))
        low = r['support'] < THR[p]
        dis_ = r['clf'] != r['label']
        n_or += low
        n_rd += dis_
        col = (220, 30, 30) if dis_ else ((230, 120, 20) if low else (190, 190, 190))
        d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                    outline=col, width=3 if (low or dis_) else 1)
        ty = y + 176
        d.text((x + 7, ty), r['file'][:13], fill=(70, 70, 70), font=F_C)
        d.text((x + 7, ty + 16), '原型 %s' % r['label'], fill=COLOR[p], font=F_C)
        d.text((x + 74, ty + 16), 'margin %.3f' % r['margin'], fill=(90, 90, 90),
               font=F_C)
        d.text((x + 7, ty + 32), '支撑 %.2f %s' % (r['support'],
                                                   '⚠' if low else 'ok'),
               fill=(230, 120, 20) if low else (40, 110, 60), font=F_C)
        d.text((x + 7, ty + 48), '分类器 %s %.2f %s' % (r['clf'], r['clf_conf'],
                                                        '✗' if dis_ else '✓'),
               fill=(220, 30, 30) if dis_ else (40, 110, 60), font=F_C)
    im.save(os.path.join(OUT, '直给抽查_%s_30张.jpg' % p), quality=92)
    print('  %s：30 张里 橙框 %d / 红框 %d' % (p, n_or, n_rd))
print('\n-> chars/直给区抽查/直给抽查_*_30张.jpg（双信号版）')
