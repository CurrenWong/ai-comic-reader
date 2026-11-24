# -*- coding: utf-8 -*-
"""为什么直给区里还有「支撑度不足」？把四个分组量化对比。

margin（原型最近邻的第一名-第二名差）测的是"在四人里排序有多确定"；
支撑度测的是"像不像这个人的典型样子"（标签证据的绝对强度）。
两者不必相关 —— 用数据验证这个说法。
"""
import io
import json
import os

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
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
SIM = np.load('data/tmp/proto_sim.npy')      # 含自匹配的原始相似度（0–2）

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

direct = [r for r in rows if r['margin'] >= 0.04]
for r in direct:
    r['low'] = r['support'] < THR[r['label']]
    r['dis'] = r['clf'] != r['label']

# 图像面积（小图往往是被遮挡/远景/难图）
area_cache = {}
def area(fn):
    if fn not in area_cache:
        with Image.open(H4 + fn) as im:
            area_cache[fn] = im.width * im.height
    return area_cache[fn]

groups = {
    'A 无旗': [r for r in direct if not r['low'] and not r['dis']],
    '橙框(支撑低)': [r for r in direct if r['low'] and not r['dis']],
    '红框(分类器不同意)': [r for r in direct if r['dis'] and not r['low']],
    '两旗都有': [r for r in direct if r['low'] and r['dis']],
}
print('=== 直给区 %d 张的分组 ===' % len(direct))
print('%-20s %5s %8s %8s %8s %8s' % ('组', '张数', 'margin', 'maxsim',
                                      '分类器置信', '图像边长'))
for name, g in groups.items():
    if not g:
        continue
    print('%-20s %5d %8.3f %8.3f %8.3f %8.0f'
          % (name, len(g),
             float(np.median([r['margin'] for r in g])),
             float(np.median([r['maxsim'] for r in g])),
             float(np.median([r['clf_conf'] for r in g])),
             float(np.median([area(r['file']) ** 0.5 for r in g]))))

print('\n=== 同一分析用在用户已确认的样本上（看哪组更常出错） ===')
conf = [r for r in rows if r['confirmed'] and r['margin'] >= 0.04]
for name, key in [('A 无旗', lambda r: not r['low'] and not r['dis']),
                  ('橙框', lambda r: r['low'] and not r['dis']),
                  ('红框', lambda r: r['dis'] and not r['low']),
                  ('两旗', lambda r: r['low'] and r['dis'])]:
    g = [r for r in conf if key(r)]
    if not g:
        continue
    wrong = sum(1 for r in g if r['label'] != r['confirmed'])
    print('  %-6s 已确认 %2d 张，原型判错 %d 张（%.0f%%）'
          % (name, len(g), wrong, 100 * wrong / len(g)))

print('\n=== 橙框是不是"难图"？ ===')
low = [r for r in direct if r['low']]
nof = [r for r in direct if not r['low']]
for nm, g in [('支撑低', low), ('支撑够', nof)]:
    a = [area(r['file']) ** 0.5 for r in g]
    print('  %-6s %4d 张：图像边长 中位 %.0f px，p25 %.0f，p75 %.0f'
          % (nm, len(g), float(np.median(a)),
             float(np.percentile(a, 25)), float(np.percentile(a, 75))))

# 各角色里"支撑低"的比例 —— 看是不是某角色特别多
print('\n=== 按角色看橙框比例（阈值取该角色已确认样本的 p05） ===')
for p in PEOPLE:
    g = [r for r in direct if r['label'] == p]
    lo = [r for r in g if r['low']]
    print('  %s：直给 %d 张，橙框 %d（%.0f%%），阈值 %.3f'
          % (p, len(g), len(lo), 100 * len(lo) / max(1, len(g)), THR[p]))

json.dump({'THR': THR,
           'groups': {k: len(v) for k, v in groups.items()},
           'low_by_person': {p: [sum(1 for r in direct if r['label'] == p and r['low']),
                                 sum(1 for r in direct if r['label'] == p)]
                             for p in PEOPLE}},
          io.open('data/tmp/support_analysis.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
