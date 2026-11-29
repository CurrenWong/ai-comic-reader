# -*- coding: utf-8 -*-
"""收集 README 要用的可核实数字。"""
import io
import json
import os
import re
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

idx = json.load(io.open('data/index.json', encoding='utf-8'))['entries']
print('页数(index.json):', len(idx))
print('卷数:', len({e['vol'] for e in idx}), '章节数:', len({e['chapter_index'] for e in idx}))

n = 0
pages = Counter()
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    if l.strip():
        r = json.loads(l)
        n += 1
        pages[r.get('page')] += 1
print('heads_v4 头图数:', n, '｜覆盖页数:', len(pages))

for f in ['data/ocr.jsonl']:
    cnt = sum(1 for l in io.open(f, encoding='utf-8') if l.strip())
    print('%s 记录数: %d' % (f, cnt))

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
tot = sum(len(v.get('entries') or []) for v in T['person'].values())
print('真值表条目:', tot)
for p, v in T['person'].items():
    e = v.get('entries') or []
    print('   %-6s %3d 条 / %2d 页' % (p, len(e), len({x.get('page') for x in e})))
print('真值表顶层键:', list(T.keys()))

print('\n--- FINDINGS.md 里关于识别率的关键数字 ---')
t = io.open('docs/FINDINGS.md', encoding='utf-8').read()
for kw in ['81.5', '74.1', '59.3', '留一', 'leave-one-out', '3387', '1305', '38.5', '54']:
    for m in re.finditer(re.escape(kw), t):
        s = t[max(0, m.start() - 110):m.start() + 110].replace('\n', ' ')
        print('  [%s] …%s…' % (kw, s))
        break
