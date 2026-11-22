# -*- coding: utf-8 -*-
"""S9c 把「已命名的头」汇总到人物上：一个人物里多个头同名，就算这个人物有了名字。"""
import json
import os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
NAMES = os.path.join(ROOT, 'data', 'head_names.json')
OUT = os.path.join(ROOT, 'data', 'person_named.json')


def main():
    graph = json.load(open(GRAPH, encoding='utf-8'))
    hn = json.load(open(NAMES, encoding='utf-8'))
    head2name = {f: v['name'] for f, v in hn.items()}

    out, named = [], 0
    for p in graph['persons']:
        c = Counter()
        ev = []
        for f in p['members']:
            n = head2name.get(f)
            if n:
                c[n] += 1
                ev.append({'head': f, 'name': n, 'src': hn[f]['source'],
                           'page': hn[f]['page'], 'ev': hn[f]['evidence']})
        name, conf = None, 0.0
        if c:
            name, k = c.most_common(1)[0]
            conf = k / max(1, len(p['members']))
            if k == 1 and len(p['members']) > 3:
                name = None          # 证据太薄，不认
        if name:
            named += 1
        out.append({'id': p['id'], 'name': name, 'conf': round(conf, 2),
                    'n_chapters': p['n_chapters'], 'pages': len(p['pages']),
                    'rep': p['rep'], 'desc': p['rep_desc'], 'evidence': ev[:4]})

    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('人物 %d ｜ 有名字 %d' % (len(out), named))
    for x in sorted([x for x in out if x['name']], key=lambda x: -x['pages']):
        print('  %-4s %-6s conf=%.2f %2d章/%3d页 证据:%s' % (
            x['id'], x['name'], x['conf'], x['n_chapters'], x['pages'],
            x['evidence'][0]['ev'][:22] if x['evidence'] else ''))


if __name__ == '__main__':
    main()
