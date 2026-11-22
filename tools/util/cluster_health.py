# -*- coding: utf-8 -*-
"""分析当前簇的质量问题：碎片化程度、覆盖率、可合并候选。"""
import collections
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

g = json.load(open('data/person_graph3.json', encoding='utf-8'))['persons']
mem = [len(p.get('members', [])) for p in g]
pgs = [len(p.get('pages', [])) for p in g]

print('簇数 %d' % len(g))
print('成员数分布：', dict(sorted(collections.Counter(mem).items())[:8]))
print('  单成员簇 %d（%.0f%%）' % (sum(1 for m in mem if m == 1), 100.0 * sum(1 for m in mem if m == 1) / len(g)))
print('页数分布：', dict(sorted(collections.Counter(pgs).items())[:8]))
print('  ≤2 页簇 %d（%.0f%%）' % (sum(1 for p in pgs if p <= 2), 100.0 * sum(1 for p in pgs if p <= 2) / len(g)))

# 覆盖率
heads = 0
for line in io.open('data/heads.jsonl', encoding='utf-8'):
    heads += len(json.loads(line)['heads'])
used = set()
for p in g:
    used |= set(p.get('members', []))
print('\nheads 总数 %d，进入簇的 %d（%.1f%%）' % (heads, len(used), 100.0 * len(used) / heads))

# 同名特征候选：尖耳/紫瞳 这类标志性描述出现在多少个簇
kw = collections.Counter()
for p in g:
    d = p.get('rep_desc', '') or ''
    for k in ('尖耳', '紫瞳', '紫色瞳孔', '大圆', '绷带', '双马尾'):
        if k in d:
            kw[k] += 1
print('\n标志性描述的簇数：', dict(kw))

# 页覆盖：一本书 1028 页，簇覆盖多少页
pages = set()
for p in g:
    pages |= set(p.get('pages', []))
print('簇覆盖页 %d / 1028（%.0f%%）' % (len(pages), 100.0 * len(pages) / 1028))
