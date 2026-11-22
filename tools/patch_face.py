# -*- coding: utf-8 -*-
import io
p = 'tools/s5c_face_match.py'
s = io.open(p, encoding='utf-8').read()
s = s.replace("""            h['key'] = '%s_%s' % (r['key'], h['i'])
            h['chapter'] = r['chapter']""",
"""            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['chapter'] = r['chapter']""")
io.open(p, 'w', encoding='utf-8').write(s)
print('ok')
