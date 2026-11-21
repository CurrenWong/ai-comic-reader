# -*- coding: utf-8 -*-
"""把逐章摘要汇总成一页概览（卷 1 前 10 章）。"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, 'chapters')
OUT = os.path.join(CH, '卷一前10章-概览.md')

files = sorted(glob.glob(os.path.join(CH, 'v1-*.md')))
rows, detail = [], []
order = ['〇〇序章', '〇一清凝', '〇二老君', '〇三暂别', '〇四玄离',
         '〇五约定', '〇六日常', '〇七画家', '〇八拜师', '〇九前行']

for key in order:
    for f in files:
        if key not in os.path.basename(f):
            continue
        txt = open(f, encoding='utf-8').read()
        head = re.search(r'^# (.+?)（卷 \d+，(p\d+–p\d+)）', txt, re.M)
        one = ''
        m = re.search(r'## 本章一句话\s*\n+(.+?)\n', txt, re.S)
        if m:
            one = ' '.join(m.group(1).split())
        n_sus = len(re.findall(r'^p\d+.*存疑|^p\d+ \[', txt, re.M))
        rows.append('| %s | %s | %s |' % (head.group(1) if head else key,
                                          head.group(2) if head else '-', one))
        detail.append((head.group(1) if head else key, one))
        break

body = ['# 卷一 前 10 章 · 机器速读', '',
        '> 由 OCR + 视觉结构化自动生成，未经人工校订；人物名多为 unknown_N + 外观描述。', '',
        '| 章 | 页 | 一句话 |', '|---|---|---|'] + rows

body += ['', '## 通读一遍的样子', '']
body += ['**%s**：%s' % (t, o) for t, o in detail]

open(OUT, 'w', encoding='utf-8').write('\n'.join(body) + '\n')
print('->', OUT, len(rows), '章')
print('\n'.join(body[:12]))
