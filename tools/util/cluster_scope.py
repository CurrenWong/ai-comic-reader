# -*- coding: utf-8 -*-
"""簇的覆盖面统计 + step07 抽样规则。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

g = json.load(open('data/person_graph3.json', encoding='utf-8'))['persons']
mem = [set(p.get('members', [])) for p in g]
uniq = set().union(*mem) if mem else set()
pages = set()
for p in g:
    pages |= set(p.get('pages', []))
print('簇数 %d，成员图合计 %d 张，去重 %d 张' % (len(g), sum(len(m) for m in mem), len(uniq)))
print('覆盖页 %d 个，最大页 %d' % (len(pages), max(pages) if pages else 0))

n = 0
conf = []
for line in io.open('data/heads.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        n += 1
        if h.get('conf') is not None:
            conf.append(h['conf'])
print('heads 总数 %d，带 conf 的 %d，conf>=0.9 的 %d'
      % (n, len(conf), sum(1 for c in conf if c >= 0.9)))

s = io.open('tools/pipeline/step07_head_clusters.py', encoding='utf-8').read()
for kw in ('conf', 'limit', 'sample', 'GLOB', 'glob'):
    hits = [l.strip() for l in s.split('\n') if kw in l and not l.strip().startswith('#')]
    if hits:
        print('\n[%s]' % kw)
        for h in hits[:6]:
            print('   ', h[:110])
