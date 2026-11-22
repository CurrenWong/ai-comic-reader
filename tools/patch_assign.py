# -*- coding: utf-8 -*-
import io
p = 'tools/assign_check.py'
s = io.open(p, encoding='utf-8').read()
s = s.replace("""        for pid in info.get('pids') or []:
            members += by[pid]['members']
        if members:
            seeds[name] = members[:3]""",
"""        for pid in info.get('pids') or []:
            members += by[pid]['members']
        if not members:                       # 玄离这类只靠规则筛出的
            rp = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
            if os.path.exists(rp):
                rd = json.load(open(rp, encoding='utf-8'))
                members = [h['file'] for h in rd.get('hits') or []][:6]
        if members:
            seeds[name] = members[:3]""")
io.open(p, 'w', encoding='utf-8').write(s)
print('patched assign_check')
