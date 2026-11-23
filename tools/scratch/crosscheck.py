# -*- coding: utf-8 -*-
"""交叉校验：对已归属的簇，用「逐头原始描述」的主特征再筛一遍。

老君的强特征：大圆/圆环耳饰、头带/额带
无限的强特征：深蓝/蓝灰发 + 无头饰 + 紫瞳/蓝绿瞳
玄离的强特征：尖耳
"""
import io
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of.setdefault(h['file'], h.get('desc') or '')

clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

LJ_MARK = ('大圆', '圆环', '头带', '额带', '白带', '黑带')
WX_MARK = ('尖耳',)
BLUE = ('深蓝', '蓝灰', '蓝色', '蓝黑')


def feat(files):
    ds = [desc_of.get(f, '') for f in files if f in desc_of]
    if not ds:
        return {}
    n = len(ds)
    out = {}
    out['lj_mark'] = sum(1 for d in ds if any(k in d for k in LJ_MARK)) / n
    out['ear'] = sum(1 for d in ds if '尖耳' in d) / n
    out['purple'] = sum(1 for d in ds if '紫' in d) / n
    out['blue'] = sum(1 for d in ds if any(k in d for k in BLUE)) / n
    out['band'] = sum(1 for d in ds if any(k in d for k in ('头带', '额带', '白带', '黑带'))) / n
    out['bigear'] = sum(1 for d in ds if '大圆' in d or '圆环' in d) / n
    out['n'] = n
    return out


print('%-6s %-5s %4s %6s %6s %6s %6s %6s  %s' %
      ('簇', '现属', '数', '老君标', '尖耳', '紫瞳', '蓝发', '无带', '建议'))
problems = []
for person, v in names.items():
    for cid in v.get('clusters', []):
        src = clusters.get(cid)
        if not src:
            continue
        f = feat(src['files'])
        if not f:
            continue
        # 建议
        if f['lj_mark'] >= 0.4:
            sug = '老君'
        elif f['ear'] >= 0.3 or f['purple'] >= 0.3:
            sug = '玄离'
        elif f['blue'] >= 0.5 and f['band'] < 0.3:
            sug = '无限'
        else:
            sug = '其他'
        flag = '' if sug == person or sug == '其他' else '  ← 疑似%s' % sug
        if flag:
            problems.append((cid, person, sug, f))
        print('%-6s %-5s %4d %5.0f%% %5.0f%% %5.0f%% %5.0f%% %5.0f%%  %s%s'
              % (cid, person, f['n'], f['lj_mark'] * 100, f['ear'] * 100,
                 f['purple'] * 100, f['blue'] * 100, f['band'] * 100, sug, flag))

print('\n需复核 %d 个簇' % len(problems))
for cid, owner, sug, f in problems:
    print('  %-6s %s → %s  老君标%.0f%% 尖耳%.0f%% 紫%.0f%% 蓝发%.0f%% 无带%.0f%%'
          % (cid, owner, sug, f['lj_mark'] * 100, f['ear'] * 100, f['purple'] * 100,
             f['blue'] * 100, f['band'] * 100))
