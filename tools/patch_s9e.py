# -*- coding: utf-8 -*-
import io
p = 'tools/s9e_scan_named.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace("""    cand.sort(key=lambda t: t[0])
    cand = [c for c in cand if c[0] < a.thr][:a.top]""",
"""    cand.sort(key=lambda t: t[0])
    cand = [c for c in cand if c[0] < a.thr][:a.top]

    # 已知证据页强制入候选（head_names 里标了这个名字的页）
    hn_path = os.path.join(ROOT, 'data', 'head_names.json')
    forced = []
    if os.path.exists(hn_path):
        hn = json.load(open(hn_path, encoding='utf-8'))
        alias = {'李清凝': '清凝'}
        ap_pages = {v['page'] for v in hn.values()
                    if alias.get(v['name'], v['name']) == a.name}
        seen = {h['key'] for _, h in cand}
        for h in heads:
            if h['page'] in ap_pages and h['key'] not in seen and h['file'] not in members:
                forced.append((0.0, h))
        print('  强制加入已知页候选 %d 个（页 %s）' % (len(forced), sorted(ap_pages)))
    cand = forced + cand""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched s9e')
