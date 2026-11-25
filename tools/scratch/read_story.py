# -*- coding: utf-8 -*-
"""能不能"读懂"这部漫画：把结构与文本摊开。
 1. 章节清单（章名本身常是主线骨架）
 2. 每章：出场角色（真值表页码 ∩ 该章页）+ 具名提及 + 代表台词
 3. 每个角色：出现章节序列 + 该角色相关台词索引
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))

# ---------- 1. 章节结构 ----------
chap = defaultdict(list)
for r, _, fs in os.walk('pages'):
    for f in fs:
        if not f.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue
        d = os.path.dirname(r)
        ch = os.path.basename(d)
        try:
            pg = int(os.path.basename(f).split('.')[0][1:])
        except Exception:
            continue
        chap[ch].append(pg)
chaps = []
for ch in sorted(chap):
    pgs = sorted(chap[ch])
    chaps.append((ch, pgs[0], pgs[-1], len(pgs)))
print('=== 章节结构：%d 章 ===' % len(chaps))
for ch, a, b, n in chaps:
    print('  %-34s p%04d-%04d (%d 页)' % (ch, a, b, n))

# ---------- 2. OCR 文本 ----------
CJK = re.compile(r'[\u4e00-\u9fff]')
page_text = defaultdict(list)
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    rec = json.loads(line)
    pg = rec.get('page')
    if pg is None:
        continue
    for ln in rec.get('lines', []):
        t = (ln.get('text') or '').strip()
        if len(CJK.findall(t)) >= 2:
            page_text[pg].append(t)
print('\n=== OCR 规模：%d 页有文本，共 %d 行 ==='
      % (len(page_text), sum(len(v) for v in page_text.values())))

# 页 → 章
page_chap = {}
for ch, a, b, n in chaps:
    for pg in chap[ch]:
        page_chap[pg] = ch

# ---------- 3. 角色出场章节 ----------
def chaps_of(person):
    s = set()
    for e in T['person'][person]['entries']:
        pg = e.get('page')
        if pg in page_chap:
            s.add(page_chap[pg])
    return s

print('\n=== 五个角色出现的章节 ===')
for p in ['清凝', '老君', '无限', '玄离', '明王']:
    cs = sorted(chaps_of(p))
    print('  %-4s %2d 章：%s' % (p, len(cs), ' '.join(c.split('-')[0] for c in cs)))

# ---------- 4. 名字提及（全书具名表） ----------
names = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))['names']
TOP = [k for k, v in sorted(names.items(), key=lambda x: -x[1]) if v >= 3][:40]
name_pages = defaultdict(set)
for pg, lines in page_text.items():
    s = ' '.join(lines)
    for nm in TOP:
        if nm in s:
            name_pages[nm].add(pg)

# ---------- 5. 每章摘要：角色 + 具名 + 代表台词 ----------
print('\n=== 每章：出场角色 / 具名提及 / 代表台词 ===')
for ch, a, b, n in chaps:
    pgs = [p for p in chap[ch]]
    who = [p for p in ['清凝', '老君', '无限', '玄离', '明王']
           if any(p in page_chap.get(pg) and pg in set(T['person'][p]['pages'])
                  for pg in pgs)]
    nm = Counter()
    lines_all = []
    for pg in pgs:
        for t in page_text.get(pg, []):
            lines_all.append((pg, t))
            for k in TOP:
                if k in t:
                    nm[k] += 1
    uniq = []
    seen = set()
    for pg, t in lines_all:
        if t not in seen:
            seen.add(t)
            uniq.append((pg, t))
    print('\n【%s】p%d-%d  五人：%s' % (ch, a, b, '、'.join(who) or '（无）'))
    if nm:
        print('   具名：%s' % ' '.join('%s×%d' % (k, v) for k, v in nm.most_common(8)))
    for pg, t in uniq[:6]:
        print('   p%04d | %s' % (pg, t[:46]))
    if len(uniq) > 6:
        mid = uniq[len(uniq) // 2: len(uniq) // 2 + 3]
        for pg, t in mid:
            print('   p%04d | %s' % (pg, t[:46]))

# ---------- 6. 角色台词索引 ----------
print('\n=== 角色相关台词索引（每角色最多 18 条，按页序）===')
KEY = {'清凝': ['清凝', '小清凝'], '老君': ['老君'], '无限': ['无限'],
       '玄离': ['玄离', '狗哥'], '明王': ['明王'], '索灵': ['索灵'],
       '郑先生': ['郑先生'], '皇受': ['皇受'], '阿根': ['阿根']}
for who, kws in KEY.items():
    hits = []
    for pg in sorted(page_text):
        for t in page_text[pg]:
            if any(k in t for k in kws):
                hits.append((pg, t))
    print('\n--- %s（%d 条命中）---' % (who, len(hits)))
    for pg, t in hits[:18]:
        print('   p%04d | %s' % (pg, t[:50]))
