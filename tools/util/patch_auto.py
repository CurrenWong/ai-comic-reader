# -*- coding: utf-8 -*-
"""修正自动分类规则：尖耳→玄离优先；蓝发需 b-r 有明显差；黑发不算蓝。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\auto_label.py'
s = io.open(P, encoding='utf-8').read()

old = """    blue = med[2] >= med[0] and med[2] >= med[1]
    if band_ratio >= 0.4 or bigear >= 0.3:
        label = '老君'
    elif blue and sat < 0.32:
        label = '无限'
    elif '尖耳' in ds and '红绳' in ds:
        label = '玄离'
    else:
        label = '其他'"""

new = """    # 蓝发判定：蓝通道需明显高于红通道（排除黑发/灰发）
    blue = (med[2] - med[0]) >= 8 and sat >= 0.12
    ear_ratio = sum(1 for d in [desc_of.get(f, '') for f in fs] if '尖耳' in d) / len(fs)
    if ear_ratio >= 0.4:
        label = '玄离'
    elif band_ratio >= 0.4 or bigear >= 0.3:
        label = '老君'
    elif blue and sat < 0.33:
        label = '无限'
    else:
        label = '其他'
    row_extra = {'ear': round(ear_ratio, 2)}"""

if old in s:
    s = s.replace(old, new)
    s = s.replace("'desc': c['descs'][0] if c['descs'] else '', 'files': fs[:8]})",
                  "'desc': c['descs'][0] if c['descs'] else '', 'files': fs[:8]})\n    row.update(row_extra)")
    io.open(P, 'w', encoding='utf-8').write(s)
    print('规则已更新')
else:
    print('锚点未找到')

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok')
