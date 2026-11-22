# -*- coding: utf-8 -*-
"""S5b 把姓名锚点回灌到人物簇：簇一旦被命名，后续章可直接沿用。"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

from step08_chapter_clusters import attrs, sim, table  # noqa: E402


CLUSTERS = os.path.join(ROOT, 'data', 'clusters.json')
ANCHORS = os.path.join(ROOT, 'data', 'anchors.jsonl')
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
THR = 0.42


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', required=True)
    a = ap.parse_args()

    cls = json.load(open(CLUSTERS, encoding='utf-8'))
    for c in cls:
        c['attrs'] = set(c['attrs'])

    anchors = [json.loads(l) for l in open(ANCHORS, encoding='utf-8')]
    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    rows = [r for r in rows if a.chapter in r['chapter']]
    pages = {r['page'] for r in rows}
    anchors = [x for x in anchors if x['page'] in pages]

    hit = 0
    for x in anchors:
        ap_ = attrs(x.get('appearance', [''])[0]) if x.get('appearance') else set()
        if not ap_:
            continue
        best, bs = None, 0.0
        for c in cls:
            s = sim(ap_, c['attrs'])
            if s > bs:
                best, bs = c, s
        if best is not None and bs >= THR:
            if not best.get('real'):
                best['real'] = x['name']
                hit += 1
            print('  锚 %-10s → 簇 %s（相似 %.2f，页 %s）'
                  % (x['name'], ','.join(map(str, best['pages'][:6])), bs, x['page']))

    json.dump([{k: (sorted(v) if isinstance(v, set) else v) for k, v in c.items()} for c in cls],
              open(CLUSTERS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # 重写 md 表
    slug = re.sub(r'[\\/:*?"<>|\s]+', '', rows[0]['chapter'])[:20]
    md = os.path.join(ROOT, 'chapters', 'v%d-%s.md' % (rows[0]['vol'], slug))
    if os.path.exists(md):
        body = open(md, encoding='utf-8').read()
        cut = body.find('## 出场人物')
        if cut > 0:
            body = body[:cut]
        open(md, 'w', encoding='utf-8').write(body.rstrip() + '\n\n' + table(cls) + '\n')

    named = [c for c in cls if c.get('real')]
    print('已命名簇 %d 个；本次新增 %d' % (len(named), hit))
    for c in named:
        print('  %-10s pages=%s' % (c['real'], ','.join(map(str, c['pages'][:8]))))


if __name__ == '__main__':
    sys.exit(main())
