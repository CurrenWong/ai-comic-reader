# -*- coding: utf-8 -*-
import io
p = 'tools/merge_final.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace("""PAIRS = [('老君', ['named_老君.json', 'named_老君_b.json']),
         ('清凝', ['named_清凝.json'])]""",
"""PAIRS = [('老君', ['named_老君.json', 'named_老君_b.json']),
         ('清凝', ['named_清凝.json']),
         ('无限', ['named_无限.json'])]""")

s = s.replace("""            d = json.load(open(p, encoding='utf-8'))
            for h in d.get('hits') or []:""",
"""            d = json.load(open(p, encoding='utf-8'))
            for h in d.get('hits') or []:""")

# 追加规则文件（desc rule）
s = s.replace("""        # 台词证据页""",
"""        # 描述规则命中（s9g 产物）
        rp = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
        if os.path.exists(rp):
            rd = json.load(open(rp, encoding='utf-8'))
            for h in rd.get('hits') or []:
                k = (h['page'], h['panel'])
                hits.setdefault(k, {'page': h['page'], 'panel': h['panel'],
                                    'file': h['file'], 'votes': 2, 'basis': 'desc_rule'})

        # 台词证据页""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched merge_final')
