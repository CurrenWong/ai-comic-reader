# -*- coding: utf-8 -*-
import io
p = 'tools/merge_final.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace("""        pages = sorted({k[0] for k in hits})""",
"""        # 兜底：直接把人工指认的 pid 的页并进来（郑先生这类没有扫描产物的）
        UNP = os.path.join(ROOT, 'data', 'user_names.json')
        if os.path.exists(UNP):
            un = json.load(open(UNP, encoding='utf-8'))
            gp = json.load(open(GRAPH, encoding='utf-8'))
            gby = {x['id']: x for x in gp['persons']}
            for pid in (un.get(name, {}).get('pids') or []):
                if pid in gby:
                    for pg in gby[pid]['pages']:
                        hits.setdefault((pg, 'x'), {'page': pg, 'panel': 'x',
                                                    'file': gby[pid]['rep'],
                                                    'votes': 1, 'basis': 'pid'})
        pages = sorted({k[0] for k in hits})""")

if "GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')" not in s:
    s = s.replace("PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')",
                  "PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')\n"
                  "GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched merge_final for pids fallback')
