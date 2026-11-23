# -*- coding: utf-8 -*-
"""判别检验：我们表里标为 X 的那些页，文本里出现的是哪个名字？

如果表里"清凝"(黑短发绿眼)所在的页文本更多提"罗小白"，或者表里"玄离"(深蓝发尖耳)
所在的页文本更多提"清凝"，就说明标注可能对错了人。
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
NAMES = ['清凝', '老君', '无限', '玄离', '罗小白', '阿根', '小黑', '狗哥']

pan = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
ocr = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()]
text = defaultdict(str)
for r in pan:
    text[r.get('page')] += ' ' + str(r.get('page_summary') or '')
for r in ocr:
    for x in (r.get('lines') or []):
        text[r.get('page')] += ' ' + str(x.get('text') or '')

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
FRONT = set(range(1, 14))          # 版权/人物表页，任何名字都会出现，剔除


def pages_of(who):
    return {e['page'] for e in final['person'][who]['entries'] if e['page']}


print('=== 各角色「表内页」上的名字出现率（已剔除 1–13 页）===')
for who in ['清凝', '老君', '无限', '玄离']:
    ps = sorted(pages_of(who) - FRONT)
    c = Counter()
    for pg in ps:
        for n in NAMES:
            if n in text.get(pg, ''):
                c[n] += 1
    tot = len(ps)
    print('\n%-4s 表内页 %d（非前13页）' % (who, tot))
    for n, k in c.most_common(8):
        print('     %-5s 出现 %3d 页  %5.1f%%' % (n, k, k / max(1, tot) * 100))

print('\n=== 反向：文本明确提到某角色「名字」的页（剔除前13页），我们表里标了什么 ===')
for n in NAMES:
    ps = sorted({p for p, t in text.items() if n in t and p not in FRONT})
    hit = Counter()
    for p in ps:
        for who in ['清凝', '老君', '无限', '玄离']:
            if p in pages_of(who):
                hit[who] += 1
    print('  %-5s 文本页 %3d → 表内命中 %s'
          % (n, len(ps), dict(hit) if hit else '（表里无任何标注）'))

print('\n=== 只看对白（OCR）里出现的名字 ===')
t2 = defaultdict(str)
for r in ocr:
    for x in (r.get('lines') or []):
        t2[r.get('page')] += ' ' + str(x.get('text') or '')
for n in NAMES:
    ps = sorted({p for p, t in t2.items() if n in t and p not in FRONT})
    hit = Counter()
    for p in ps:
        for who in ['清凝', '老君', '无限', '玄离']:
            if p in pages_of(who):
                hit[who] += 1
    print('  %-5s 对白页 %3d → 表内命中 %s' % (n, len(ps), dict(hit) or '（无）'))
