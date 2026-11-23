# -*- coding: utf-8 -*-
"""修：蓝灰算蓝发；统计时包含已命名簇（仅用于验证规则，不重分配）。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\auto_label_v2.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("""    hair_col = Counter(hairs).most_common(1)[0][0] if hairs else ''""",
              """    hair_col = Counter(hairs).most_common(1)[0][0] if hairs else ''
    if '蓝' in hairs:            # 「蓝灰」「深蓝」都算蓝发
        hair_col = '蓝'""")

s = s.replace("""rows = []
for c in clusters:
    if c['n'] < 6:
        continue
    fs = [f for f in c['files'] if f not in named_files]
    if len(fs) < 6:
        continue
    st = stats(c['id'])
    if not st:
        continue""",
              """rows = []
for c in clusters:
    if c['n'] < 6:
        continue
    fs = [f for f in c['files'] if f not in named_files]
    st = stats(c['id'])
    if not st:
        continue
    is_named = len(fs) < 6      # 已归入某人物的簇（仅验证规则用）""")

s = s.replace("""    rows.append({'id': c['id'], 'n': len(fs), 'pages': len(c['pages']),
                 'label': label, 'files': fs[:8], **st})""",
              """    rows.append({'id': c['id'], 'n': max(len(fs), 6), 'pages': len(c['pages']),
                 'label': label, 'files': (fs or c['files'])[:8],
                 'named': is_named, **st})""")

io.open(P, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('ok')
