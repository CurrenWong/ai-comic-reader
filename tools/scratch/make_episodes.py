# -*- coding: utf-8 -*-
"""逐话梗概（机器抽取稿）：96 话 + 序章，每话挑出最 salient 的台词 + 出场角色 + 具名提及。
不编故事：只做"这句话从哪来"的抽取，附页码，便于人复核。
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
CJK = re.compile(r'[\u4e00-\u9fff]')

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
    chapters[parts[-2] if len(parts) >= 2 else '?'].append(pg)
for c in chapters:
    chapters[c].sort()


def ch_key(ch):
    m = re.search(r'ch(\d+)', ch)
    return (int(m.group(1)) if m else 999, ch)


# 话号 → 中文数字排序用标题里的前缀
def talk_title(ch):
    """话号固定两位中文数字：〇一=1、一〇=10、四三=43（"四三二狗"=话43《二狗》）、
    九〇=90（"九〇五台"=话90《五台》）。"""
    m = re.search(r'-([〇一二三四五六七八九十]{2})(.+)$', ch)
    return (m.group(1), m.group(2)) if m else ('', ch)


CN = {'〇': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7,
      '八': 8, '九': 9}


def cn2int(s):
    """话号是逐位数字写法：〇一=1、一〇=10、二八=28、九六=96。"""
    if not s:
        return 0
    try:
        return int(''.join(str(CN[c]) for c in s))
    except KeyError:
        return 0


items = []
for ch, pgs in sorted(chapters.items(), key=lambda x: ch_key(x[0])):
    num, title = talk_title(ch)
    items.append((cn2int(num), ch, title, pgs))
items.sort(key=lambda x: (x[0], x[1]))
chaps = [(ch, pgs) for _n, ch, _t, pgs in items]   # 按话号顺序
names = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))['names']
TOP = [k for k, v in sorted(names.items(), key=lambda x: -x[1]) if v >= 3][:30]
FIVE = ['清凝', '老君', '无限', '玄离', '明王']
pg_sets = {p: set(T['person'][p]['pages']) for p in FIVE}

md = ['# 逐话梗概（机器抽取稿）', '',
      '> 生成：%s｜数据：ocr.jsonl（886 页有字）+ truth_final.json（在场角色）',
      '> **这是"挑重点台词"，不是我写的故事**——每话 4-6 句原话 + 页码，人可直接复核。',
      '> 排序按全书页序；括号里是页码。', '']

for _num, ch, _title, pgs in items:
    lines = []
    for pg in pgs:
        for t in page_text.get(pg, []):
            lines.append((pg, t))
    if not lines:
        continue
    # 角色在场
    who = [p for p in FIVE if any(pg in pg_sets[p] for pg in pgs)]
    # 具名提及
    nm = Counter()
    for pg, t in lines:
        for k in TOP:
            if k in t:
                nm[k] += 1
    # 挑 salient：含名字 / 有语气标点 / 长度适中 / 去重
    scored = []
    seen = set()
    for pg, t in lines:
        if t in seen:
            continue
        seen.add(t)
        sc = 0
        if any(k in t for k in FIVE):
            sc += 3
        if any(k in t for k in TOP):
            sc += 2
        if t.endswith(('！', '？', '。', '…')):
            sc += 1
        n = len(CJK.findall(t))
        if 5 <= n <= 26:
            sc += 2
        elif n > 26:
            sc += 1
        if any(k in t for k in ('师父', '大人', '妖', '死', '杀', '救', '约定',
                               '离开', '回来', '等', '剑', '命')):
            sc += 2
        scored.append((sc, pg, t))
    scored.sort(key=lambda x: (-x[0], x[1]))
    pick, used = [], set()
    for sc, pg, t in scored:
        if len(pick) >= 6:
            break
        key = t[:8]
        if key in used:
            continue
        used.add(key)
        pick.append((pg, t))
    pick.sort(key=lambda x: x[0])

    num, title = _num, _title
    md.append('## 第%d话《%s》（p%d-%d）' % (num, title, pgs[0], pgs[-1]))
    md.append('- 在场（真值表覆盖）：%s' % ('、'.join(who) or '—'))
    if nm:
        md.append('- 具名提及：%s' % '  '.join('%s×%d' % (k, v) for k, v in nm.most_common(6)))
    for pg, t in pick:
        md.append('- p%04d 「%s」' % (pg, t[:40]))
    md.append('')

io.open('docs/逐话梗概.md', 'w', encoding='utf-8').write('\n'.join(md))
print('写出 docs/逐话梗概.md：%d 话，%d 行' % (len(items), len(md)))
# 打印几话样例
txt = '\n'.join(md)
i = txt.find('## 第〇〇话')
j = txt.find('## 第〇三话')
print(txt[i:j][:1200])
