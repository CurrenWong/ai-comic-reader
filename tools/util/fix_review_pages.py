# -*- coding: utf-8 -*-
"""修：核对台里已命名人物的覆盖页数显示为 0（页号取自 heads_full.jsonl）。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_review_html.py'
s = io.open(P, encoding='utf-8').read()

old = """people = []
for name, fs in named.items():
    pages = sorted({c['page'] for c in clusters for f in c['files'] if f in set(fs)})
    people.append({'name': name, 'n': len(fs), 'pages': pages,
                   'files': fs[:12]})"""

new = """# 文件 → 页号（从 heads_full.jsonl 建映射）
f2p = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        f2p.setdefault(h['file'], int(r['page']))

people = []
for name, fs in named.items():
    pages = sorted({f2p[f] for f in fs if f in f2p})
    people.append({'name': name, 'n': len(fs), 'pages': pages,
                   'files': fs[:12]})"""

if old in s:
    s = s.replace(old, new)
    io.open(P, 'w', encoding='utf-8').write(s)
    print('已修')
else:
    print('锚点未找到（可能已修）')

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok')
