# -*- coding: utf-8 -*-
"""盘点现有视觉/结构化资产，为"谁在说/在干什么"方案给出真实地基。"""
import io
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')


def nlines(p):
    if not os.path.exists(p):
        return None
    n = 0
    for _ in io.open(p, encoding='utf-8'):
        n += 1
    return n


print('=== 现有资产 ===')
for p in ['data/ocr.jsonl', 'data/pages.vlm.jsonl', 'data/bubbles.jsonl',
          'data/named_evidence.json', 'data/characters.json', 'data/truth_final.json',
          'data/anchors.jsonl', 'data/ocr_words.json', 'data/tmp/panel_emb_siglip.json']:
    n = nlines(p)
    sz = os.path.getsize(p) // 1024 if os.path.exists(p) else 0
    print('  %-34s %s  %d KB' % (p, ('%d 行' % n) if n is not None else '—', sz))

# VLM 页级结构化的字段与覆盖
p = 'data/pages.vlm.jsonl'
if os.path.exists(p):
    keys, panels, chars, acts, samples = Counter(), 0, 0, 0, []
    npg = 0
    for line in io.open(p, encoding='utf-8'):
        rec = json.loads(line)
        v = rec.get('vlm') or {}
        npg += 1
        keys.update(v.keys())
        panels += len(v.get('panels') or [])
        for c in (v.get('characters') or []):
            chars += 1
        if v.get('page_summary'):
            samples.append((rec.get('file'), v['page_summary'])[:2])
    print('\n=== pages.vlm.jsonl 覆盖与字段 ===')
    print('  页数：%d ｜ panel 条目：%d ｜ characters 条目：%d' % (npg, panels, chars))
    print('  字段：%s' % dict(keys))
    for f, s in samples[:3]:
        print('  样例 %s → %s' % (f, str(s)[:120]))

# 气泡
p = 'data/bubbles.jsonl'
if os.path.exists(p):
    rec = json.loads(next(iter(io.open(p, encoding='utf-8'))))
    print('\n=== bubbles.jsonl 首条字段 ===')
    print('  ', json.dumps(rec, ensure_ascii=False)[:400])

# 头图与人物挂接现状
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
heads = len(os.listdir('chars/temp/heads_v4'))
named = sum(v['n'] for v in T['person'].values())
print('\n=== 头图/人物挂接 ===')
print('  头图总数：%d ｜ 已命名(真值表)：%d (%.1f%%) ｜ 未命名：%d'
      % (heads, named, 100 * named / heads, heads - named))
descs = sum(1 for v in T['person'].values() for e in v['entries'] if e.get('desc'))
print('  带外貌描述的条目：%d' % descs)
