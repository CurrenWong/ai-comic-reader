# -*- coding: utf-8 -*-
"""修正 owner 判定：按簇内文件占比最大的那个人归属，并输出建议修正清单。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\auto_label_v3.py'
s = io.open(P, encoding='utf-8').read()

old = """        owner = None
        for pn, fs in pf.items():
            if any(f in set(fs) for f in clusters[r['id']]['files']):
                owner = pn
                break"""

new = """        cf = set(clusters[r['id']]['files'])
        owner, best_frac = None, 0.0
        for pn, fs in pf.items():
            fs = set(fs)
            if not fs:
                continue
            frac = len(cf & fs) / max(1, len(cf & fs) + len(cf - fs))
            if frac > best_frac:
                owner, best_frac = pn, frac"""

if old in s:
    s = s.replace(old, new)
    io.open(P, 'w', encoding='utf-8').write(s)
    print('owner 判定已修')
else:
    print('锚点未找到')

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok')
