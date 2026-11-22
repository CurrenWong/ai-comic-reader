# -*- coding: utf-8 -*-
"""S6c 把「有证据的名字」挂到格子上（不依赖人物图）。

来源 data/head_names.json（self_intro / 单头格喊名）。
输出：data/panels.jsonl 的 pn['named'] = [{name, src, evidence}]
"""
import sys
import json
import os


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
NAMES = os.path.join(ROOT, 'data', 'head_names.json')

ALIAS = {'李清凝': '清凝'}


def main():
    hn = json.load(open(NAMES, encoding='utf-8'))
    by_panel = {}
    for f, v in hn.items():
        nm = ALIAS.get(v['name'], v['name'])
        by_panel.setdefault((v['page'], str(v['panel'])), []).append(
            {'name': nm, 'src': v['source'], 'evidence': v['evidence']})

    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    n = 0
    for r in rows:
        for pn in r['panels']:
            pn['named'] = []          # 每次重建，避免旧标注残留
            got = by_panel.get((r['page'], str(pn.get('id'))))
            if got:
                # 去重
                seen, uniq = set(), []
                for g in got:
                    if g['name'] not in seen:
                        seen.add(g['name'])
                        uniq.append(g)
                pn['named'] = uniq
                n += 1
    with open(PANELS, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('已标注名字的格 %d 个' % n)
    for r in rows:
        for pn in r['panels']:
            if pn.get('named'):
                print('  p%-4d 格%-3s %s  ← %s' % (r['page'], pn.get('id'),
                                                   [x['name'] for x in pn['named']],
                                                   (pn.get('dialogue') or '')[:24]))


if __name__ == '__main__':
    main()
