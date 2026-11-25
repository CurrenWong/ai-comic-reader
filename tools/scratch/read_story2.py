# -*- coding: utf-8 -*-
"""正确版：全局页 → 话（章）映射 → 剧情骨架。
输出：话清单（话名=第N话《标题》）、每话角色/具名/代表台词、五人各自的线。
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
CJK = re.compile(r'[\u4e00-\u9fff]')

# ---------- 全局页 → 文件路径 → 话目录 ----------
page_file, page_text, file_page = {}, defaultdict(list), {}
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    rec = json.loads(line)
    pg, f = rec.get('page'), rec.get('file')
    if pg is None:
        continue
    page_file[pg] = f
    file_page[f] = pg
    for ln in rec.get('lines', []):
        t = (ln.get('text') or '').strip()
        if len(CJK.findall(t)) >= 2:
            page_text[pg].append(t)

chapters = defaultdict(list)
for f, pg in file_page.items():
    parts = f.split('/')
    ch = parts[-2] if len(parts) >= 2 else '?'
    chapters[ch].append(pg)
for ch in chapters:
    chapters[ch].sort()

# 说话顺序：按章号排
def ch_key(ch):
    m = re.search(r'ch(\d+)', ch)
    return int(m.group(1)) if m else 999
chaps = sorted(chapters.items(), key=lambda x: ch_key(x[0]))

print('=== 话/章 清单：%d ===' % len(chaps))
for ch, pgs in chaps:
    who = []
    for p in ['清凝', '老君', '无限', '玄离', '明王']:
        ps = set(T['person'][p]['pages'])
        if any(pg in ps for pg in pgs):
            who.append(p)
    print('  %-26s p%04d-%04d (%3d页)  %s'
          % (ch, pgs[0], pgs[-1], len(pgs), '、'.join(who)))

# ---------- 具名提及 ----------
names = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))['names']
TOP = [k for k, v in sorted(names.items(), key=lambda x: -x[1]) if v >= 2][:45]

print('\n=== 具名提及榜（全书）===')
for k in TOP[:28]:
    pgs = sorted([pg for pg, ls in page_text.items() if any(k in t for t in ls)])
    print('  %-8s %3d 次  出现于 %d 页（p%s…）'
          % (k, names[k], len(pgs), ','.join(str(x) for x in pgs[:9])))

# ---------- 关键词扫描：找剧情节点 ----------
KEYS = ['师父', '徒弟', '大会', '妖', '剑', '死', '活', '杀', '救', '回家', '离开',
        '师父他', '小清凝', '狗哥', '皇受', '索灵', '郑先生', '阿根', '蓝溪镇',
        '三年前', '十年前', '回忆', '梦', '答应', '约定', '等', '无限大人', '大人']
print('\n=== 关键词命中页（剧情节点线索）===')
for k in KEYS:
    hits = []
    for pg in sorted(page_text):
        if any(k in t for t in page_text[pg]):
            hits.append(pg)
    if hits:
        print('  %-6s %3d 页：%s' % (k, len(hits),
              ','.join(str(x) for x in hits[:22])))

# ---------- 五人各自的台词线 ----------
print('\n=== 五人台词线（按页序，命中名字的句子）===')
KEY = {'清凝': ['清凝'], '老君': ['老君'], '无限': ['无限'], '玄离': ['玄离', '狗哥'],
       '明王': ['明王'], '索灵': ['索灵'], '郑先生': ['郑先生'], '皇受': ['皇受']}
for who, kws in KEY.items():
    hits = []
    for pg in sorted(page_text):
        for t in page_text[pg]:
            if any(k in t for k in kws):
                hits.append((pg, t))
    print('\n--- %s：%d 句 ---' % (who, len(hits)))
    for pg, t in hits[:30]:
        print('   p%04d | %s' % (pg, t[:52]))

# ---------- 每话代表台词（前几话 + 有名字的那几话）----------
print('\n=== 各话代表台词（挑有具名提及的话）===')
for ch, pgs in chaps:
    nm = Counter()
    lines = []
    for pg in pgs:
        for t in page_text.get(pg, []):
            lines.append((pg, t))
            for k in TOP:
                if k in t:
                    nm[k] += 1
    if not nm:
        continue
    seen, uniq = set(), []
    for pg, t in lines:
        if t not in seen:
            seen.add(t)
            uniq.append((pg, t))
    print('\n【%s】p%d-%d 具名:%s' % (ch, pgs[0], pgs[-1],
          ' '.join('%s×%d' % (k, v) for k, v in nm.most_common(6))))
    for pg, t in uniq[:8]:
        print('   p%04d | %s' % (pg, t[:50]))
