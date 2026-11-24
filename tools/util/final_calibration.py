# -*- coding: utf-8 -*-
"""最终校准：以「分类器判定」为标签、以「原型 margin」为路由信号，看分档准确率。"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))
clf_pred = np.load('data/tmp/pred_fused.npy')
for r in rows:
    r['clf'] = str(clf_pred[hidx[r['file']]])

# 已确认样本：分类器判定（注意这是**用全部锚点训练**的模型，
# 其在该样本上的准确率是乐观的；LOO 才是诚实值 98.7%）
conf = [r for r in rows if r['confirmed']]
print('=== 已确认样本 (%d 张) ===' % len(conf))
buckets = [('margin <0.04（待判）', lambda r: r['margin'] < 0.04),
           ('0.04–0.12', lambda r: 0.04 <= r['margin'] < 0.12),
           ('≥0.12', lambda r: r['margin'] >= 0.12)]
for name, f in buckets:
    g = [r for r in conf if f(r)]
    if not g:
        print('  %-18s 0 张' % name)
        continue
    acc = sum(1 for r in g if r['clf'] == r['confirmed']) / len(g)
    print('  %-18s %3d 张，分类器判定正确 %3d → %.1f%%'
          % (name, len(g), round(acc * len(g)), acc * 100))

# 全库分档（用分类器判定）
direct = [r for r in rows if r['margin'] >= 0.04]
amb = [r for r in rows if r['margin'] < 0.04]
print('\n=== 全库 3414 张的最终分档 ===')
print('  直给（margin≥0.04）：%d 张（%.0f%%）→ 标签用分类器判定'
      % (len(direct), 100 * len(direct) / len(rows)))
print('  待人眼（margin<0.04）：%d 张（%.0f%%）'
      % (len(amb), 100 * len(amb) / len(rows)))
print('\n  标签分布（分类器判定，全库）：')
from collections import Counter
print('    %s' % dict(Counter(r['clf'] for r in rows)))
print('  标签分布（分类器判定，仅待判区）：')
print('    %s' % dict(Counter(r['clf'] for r in amb)))

# 红框：直给区里两法分歧
red = [r for r in direct if r['clf'] != r['label']]
print('\n  直给区里两法分歧：%d 张 → 按分类器改判（依据：分歧时分类器 7/7 正确）' % len(red))
print('  改判后各类净变化：')
for p in PEOPLE:
    before = sum(1 for r in rows if r['label'] == p)
    after = sum(1 for r in rows if r['clf'] == p)
    print('    %s：原型 %d → 分类器 %d（%+d）' % (p, before, after, after - before))
json.dump({'direct': len(direct), 'amb': len(amb), 'red': len(red),
           'clf_dist': dict(Counter(r['clf'] for r in rows)),
           'amb_dist': dict(Counter(r['clf'] for r in amb))},
          io.open('data/tmp/final_split.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
