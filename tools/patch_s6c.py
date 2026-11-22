# -*- coding: utf-8 -*-
import io
p = 'tools/s6c_attach_names.py'
s = io.open(p, encoding='utf-8').read()
s = s.replace("""        for pn in r['panels']:
            got = by_panel.get((r['page'], str(pn.get('id'))))""",
"""        for pn in r['panels']:
            pn['named'] = []          # 每次重建，避免旧标注残留
            got = by_panel.get((r['page'], str(pn.get('id'))))""")
io.open(p, 'w', encoding='utf-8').write(s)
print('patched s6c')
