# -*- coding: utf-8 -*-
import io
p = 'tools/merge_final.py'
s = io.open(p, encoding='utf-8').read()

if 'extra_members' not in s:
    s = s.replace("""        # 兜底：直接把人工指认的 pid 的页并进来""",
"""        # 人工拆簇后单独归入的头（extra_members）
        UNP0 = os.path.join(ROOT, 'data', 'user_names.json')
        if os.path.exists(UNP0):
            un0 = json.load(open(UNP0, encoding='utf-8'))
            extra = un0.get(name, {}).get('extra_members') or []
            if extra:
                hp = {}
                for line in open(os.path.join(ROOT, 'data', 'heads.jsonl'), encoding='utf-8'):
                    rr = json.loads(line)
                    for hh in rr['heads']:
                        hp[hh['file']] = rr['page']
                for f in extra:
                    pg = hp.get(f)
                    if pg:
                        hits.setdefault((pg, 'x'), {'page': pg, 'panel': 'x', 'file': f,
                                                    'votes': 1, 'basis': 'manual_split'})
                pages = sorted({k[0] for k in hits})

        # 兜底：直接把人工指认的 pid 的页并进来""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched merge_final with extra_members')
