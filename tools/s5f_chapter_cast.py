# -*- coding: utf-8 -*-
"""S5f 章节人物表：每章取 4–6 个"主要人物"，再跨章比代表人物。

依据：漫画一章的在场人物很少（通常 2–6 个），频繁出现的就是主角团；
        背景兵、路人只在个别格出现，天然被频次筛掉。

输出：
  data/casts.json       每章 cast（代表头 + 页 + 头数）
  控制台：跨章合并后的估算人数
"""
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys_path = os.path.join(ROOT, 'tools')
import sys
sys.path.insert(0, sys_path)
from s5e_person_clusters import hair_of, style_of, hair_hist, dist  # noqa: E402

HEADS = os.path.join(ROOT, 'data', 'heads.jsonl')
OUT = os.path.join(ROOT, 'data', 'casts.json')
K = 6
THR = 0.30


def main():
    rows = [json.loads(l) for l in open(HEADS, encoding='utf-8')]
    heads = []
    for r in rows:
        for h in r['heads']:
            h = dict(h)
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['chapter'] = r['chapter']
            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            h['hair'] = hair_of(h.get('desc'))
            h['style'] = style_of(h.get('desc'))
            h['hist'] = hair_hist(h['file'])
            heads.append(h)

    by_ch = {}
    for h in heads:
        by_ch.setdefault(h['chapter'], []).append(h)

    casts = []
    for ch, hs in by_ch.items():
        groups = {}
        for h in hs:
            groups.setdefault((h['hair'], h['style']), []).append(h)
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
                                  'hair': h['hair'], 'style': h['style']})
            clusters += local
        # 频次排序：页数优先，其次头数
        clusters.sort(key=lambda c: (-len(c['pages']), -len(c['heads'])))
        cast = []
        for c in clusters[:K]:
            rep = sorted(c['heads'], key=lambda h: -(h['size'][0] * h['size'][1]))[0]
            cast.append({'rep': rep['file'], 'rep_desc': rep.get('desc'),
                         'hair': c['hair'], 'style': c['style'],
                         'pages': sorted(c['pages']), 'n': len(c['heads']),
                         'hist': c['hist']})
        casts.append({'chapter': ch, 'vol': hs[0].get('vol'), 'pages': len({h['page'] for h in hs}),
                      'heads': len(hs), 'cast': cast})

    # 跨章合并（仅对 cast 代表人物，代价很小）
    persons = []
    for c in casts:
        for m in c['cast']:
            best, bd = None, 9.9
            for p in persons:
                if p['hair'] != m['hair']:
                    continue
                d = dist(m['hist'], p['hist'])
                if d < bd:
                    best, bd = p, d
            if best is not None and bd < 0.22:
                best['chapters'].append(c['chapter'])
                best['pages'].update(m['pages'])
            else:
                persons.append({'hair': m['hair'], 'style': m['style'], 'hist': m['hist'],
                                'rep': m['rep'], 'rep_desc': m['rep_desc'],
                                'chapters': [c['chapter']], 'pages': set(m['pages'])})
    for p in persons:
        p['pages'] = sorted(p['pages'])

    json.dump({'k': K, 'casts': casts,
               'persons': [{k: v for k, v in p.items() if k != 'hist'} for p in persons]},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    sizes = [len(c['cast']) for c in casts]
    print('章 %d ｜ 每章 cast 均值 %.1f ｜ 各章 head 合计 %d'
          % (len(casts), sum(sizes) / len(sizes), sum(c['heads'] for c in casts)))
    print('cast 槽位合计 %d → 跨章合并后估算人数 %d' % (sum(sizes), len(persons)))
    print('\n出现章数最多的几个人物：')
    for p in sorted(persons, key=lambda p: -len(p['chapters']))[:12]:
        print('  %2d章 %3d页 (%s,%s) %s' % (len(p['chapters']), len(p['pages']),
                                            p['hair'], p['style'], (p['rep_desc'] or '')[:38]))


if __name__ == '__main__':
    main()
