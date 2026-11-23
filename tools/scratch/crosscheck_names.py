# -*- coding: utf-8 -*-
"""用文本层里的「人名提及」交叉验证角色表。

思路：OCR 对白 + 页摘要里出现「清凝/老君/无限/玄离」等名字的页 = 该角色出场的
弱证据。拿它去比对真值表标注（谁的头图出现在哪些页），就能估出标注的准/漏。
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

ocr = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()]
pan = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
ov = [json.loads(l) for l in io.open('data/pages.vlm.jsonl', encoding='utf-8') if l.strip()]

# anchors.jsonl 是否已有名字→页
try:
    anc = [json.loads(l) for l in io.open('data/anchors.jsonl', encoding='utf-8')
           if l.strip()]
    print('anchors.jsonl：%d 条，name 例：%s'
          % (len(anc), Counter(str(a.get('name')) for a in anc).most_common(8)))
except Exception as e:
    print('anchors.jsonl 读取失败', e)

NAMES = ['清凝', '老君', '无限', '玄离', '罗小白', '阿根', '小黑', '狗哥', '郑先生']

text_of = defaultdict(str)
for r in pan:
    text_of[r.get('page')] += ' ' + str(r.get('page_summary') or '')
for r in ocr:
    for x in (r.get('lines') or []):
        text_of[r.get('page')] += ' ' + str(x.get('text') or '')
for r in ov:
    v = r.get('vlm')
    f = str(r.get('file') or '')
    m = re.search(r'p(\d+)\.jpg$', f)
    if m and isinstance(v, dict):
        text_of[int(m.group(1))] += ' ' + json.dumps(v, ensure_ascii=False)

name_pages = {n: set() for n in NAMES}
for pg, t in text_of.items():
    for n in NAMES:
        if n in t:
            name_pages[n].add(pg)
print('\n=== 文本层里各名字出现的页数 ===')
for n in NAMES:
    print('  %-6s %4d 页  例：%s' % (n, len(name_pages[n]),
                                    sorted(name_pages[n])[:10]))

# 真值表标注的页
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
tbl = {}
for p in ['清凝', '老君', '无限', '玄离']:
    tbl[p] = {e['page'] for e in final['person'][p]['entries'] if e['page']}
print('\n=== 交叉验证：文本提到 X 的页 vs 表里标 X 的页 ===')
print('%-6s %8s %8s %8s %10s %10s' % ('角色', '文本页数', '表内页数', '交集',
                                      '表命中率', '文本命中率'))
for p in ['清凝', '老君', '无限', '玄离']:
    a, b = name_pages[p], tbl[p]
    inter = a & b
    print('%-6s %8d %8d %8d %9.1f%% %9.1f%%'
          % (p, len(a), len(b), len(inter),
             len(inter) / max(1, len(b)) * 100, len(inter) / max(1, len(a)) * 100))

print('\n=== 表里标了 X、但该页文本完全没提任何四个人名的页（可能漏标/误标）===')
allname = set().union(*[name_pages[p] for p in ['清凝', '老君', '无限', '玄离']])
for p in ['清凝', '老君', '无限', '玄离']:
    only = sorted(tbl[p] - allname)
    print('  %-4s %3d 页：%s' % (p, len(only), only[:12]))

print('\n=== 文本提了 X、但该页表里没有任何 X 的页 ===')
for p in ['清凝', '老君', '无限', '玄离']:
    miss = sorted(name_pages[p] - tbl[p])
    print('  %-4s %3d 页：%s' % (p, len(miss), miss[:12]))

# 老君/无限 专项：两名的页集合是否可分
print('\n=== 老君 vs 无限（用文本名提及来解套）===')
lj, wx = name_pages['老君'], name_pages['无限']
print('  文本里 老君 %d 页、无限 %d 页，重叠 %d 页' % (len(lj), len(wx), len(lj & wx)))
print('  老君页（前 20）：%s' % sorted(lj)[:20])
print('  无限页（前 20）：%s' % sorted(wx)[:20])
print('  表内 老君页 %d、无限页 %d，重叠 %d'
      % (len(tbl['老君']), len(tbl['无限']), len(tbl['老君'] & tbl['无限'])))
