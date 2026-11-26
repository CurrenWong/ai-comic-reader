# -*- coding: utf-8 -*-
"""S5f2 章节人物表 v2：排序改成「出场强度 + 锚点强制入选」。

v1 的错：按「出现页数」排序，谁铺满页谁排前面 → 群像士兵把主角挤掉
（实测 〇〇 序章 的前 6 名里没有清凝，而 p19 正是她自报姓名的一格）。

v2 的规则：
  score = 出现头的个数 + 3×出现页数 + 20(命中姓名锚点)
并且：凡命中「我叫X」锚点的格子，其所在簇强制进 cast 并直接命名。
"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

from step07_head_clusters import hair_of, style_of, hair_hist, dist  # noqa: E402


# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
ANCHORS = os.path.join(ROOT, 'data', 'anchors.jsonl')
OUT = os.path.join(ROOT, 'data', 'casts2.json')
K = 6
THR = 0.30


def main():
    rows = [json.loads(l) for l in open(HEADS, encoding='utf-8')]
    heads = []
    for r in rows:
        for h in r['heads']:
            h = dict(h)
            h.update({'page': r['page'], 'panel': r['panel'], 'chapter': r['chapter'],
                      'key': 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])})
            h['hair'] = hair_of(h.get('desc'))
            h['style'] = style_of(h.get('desc'))
            h['hist'] = hair_hist(h['file'])
            heads.append(h)

    anchors = {}
    if os.path.exists(ANCHORS):
        for line in open(ANCHORS, encoding='utf-8'):
            a = json.loads(line)
            anchors[(a['page'], str(a['panel']))] = a['name']

    by_ch = defaultdict(list)
    for h in heads:
        by_ch[h['chapter']].append(h)

    casts = []
    for ch, hs in by_ch.items():
        groups = defaultdict(list)
        for h in hs:
            groups[(h['hair'], h['style'])].append(h)
        clusters = []
        for key, g in groups.items():
            g.sort(key=lambda h: -(h['size'][0] * h['size'][1]))
            local = []
            for h in g:
                best, bd = None, 9.9
                for c in local:
                    d = dist(h['hist'], c['hist'])
                    if d < bd:
                        best, bd = c, d
                if best is not None and bd < THR:
                    best['heads'].append(h)
                    best['pages'].add(h['page'])
                else:
                    local.append({'heads': [h], 'pages': {h['page']}, 'hist': h['hist'],
                                  'hair': h['hair'], 'style': h['style'], 'name': None})
            clusters += local

        for c in clusters:
            c['anchored'] = None
            for h in c['heads']:
                nm = anchors.get((h['page'], str(h['panel'])))
                if nm:
                    c['anchored'] = nm
                    c['name'] = nm
                    break
            c['score'] = len(c['heads']) + 3 * len(c['pages']) + (20 if c['anchored'] else 0)

        clusters.sort(key=lambda c: -c['score'])
        cast = []
        for c in clusters[:K]:
            rep = sorted(c['heads'], key=lambda h: -(h['size'][0] * h['size'][1]))[0]
            cast.append({'rep': rep['file'], 'rep_desc': rep.get('desc'),
                         'name': c['name'], 'hair': c['hair'], 'style': c['style'],
                         'pages': sorted(c['pages']), 'n': len(c['heads']),
                         'score': round(c['score'], 1), 'anchored': c['anchored']})
        casts.append({'chapter': ch, 'pages': len({h['page'] for h in hs}),
                      'heads': len(hs), 'cast': cast})

    casts.sort(key=lambda c: min(c['cast'][0]['pages']) if c['cast'] else 0)
    json.dump({'k': K, 'casts': casts}, open(OUT, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    print('章 %d' % len(casts))
    for c in casts:
        if '清凝' in c['chapter'] or '老君' in c['chapter']:
            print('\n%s（%d 页 / %d 头）' % (c['chapter'], c['pages'], c['heads']))
            for i, m in enumerate(c['cast'], 1):
                print('  %d. %-6s %2d页 %2d头 score=%-5s %s' % (
                    i, m['name'] or '-', len(m['pages']), m['n'], m['score'],
                    (m['rep_desc'] or '')[:34]))


if __name__ == '__main__':
    sys.exit(main())
