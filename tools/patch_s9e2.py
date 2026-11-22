# -*- coding: utf-8 -*-
import io
p = 'tools/s9e_scan_named.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace("""    ap.add_argument('--pids', required=True)""",
"""    ap.add_argument('--pids', default='')
    ap.add_argument('--seeds', default='', help='逗号分隔的头文件路径，优先于 --pids')""")

s = s.replace("""    g = json.load(open(GRAPH, encoding='utf-8'))
    pids = [x.strip() for x in a.pids.split(',')]""",
"""    g = json.load(open(GRAPH, encoding='utf-8'))
    pids = [x.strip() for x in a.pids.split(',') if x.strip()]""")

s = s.replace("""    if not members:
        raise SystemExit('这些 pid 没有成员')

    seeds = sorted(set(members), key=lambda f: -quality(os.path.join(ROOT, f)))[:3]""",
"""    if a.seeds:
        seeds = [x.strip().replace('\\\\', '/') for x in a.seeds.split(',') if x.strip()]
        print('%s：手工指定种子 %d 张' % (a.name, len(seeds)))
    else:
        if not members:
            raise SystemExit('这些 pid 没有成员')
        seeds = sorted(set(members), key=lambda f: -quality(os.path.join(ROOT, f)))[:3]""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched s9e for --seeds')
