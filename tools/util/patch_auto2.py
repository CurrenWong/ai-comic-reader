# -*- coding: utf-8 -*-
"""修 auto_label.py 的 ear_ratio 写入位置。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\auto_label.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("""    rows.append({'id': c['id'], 'n': len(fs), 'pages': len(c['pages']),
                 'rgb': [int(v) for v in med], 'sat': round(sat, 2),
                 'band': round(band_ratio, 2), 'label': label,
                 'desc': c['descs'][0] if c['descs'] else '', 'files': fs[:8]})
    row.update(row_extra)""",
              """    rows.append({'id': c['id'], 'n': len(fs), 'pages': len(c['pages']),
                 'rgb': [int(v) for v in med], 'sat': round(sat, 2),
                 'band': round(band_ratio, 2), 'ear': round(ear_ratio, 2),
                 'label': label,
                 'desc': c['descs'][0] if c['descs'] else '', 'files': fs[:8]})""")

s = s.replace("    row_extra = {'ear': round(ear_ratio, 2)}\n", "")

io.open(P, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('ok')
