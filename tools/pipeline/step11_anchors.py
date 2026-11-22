# -*- coding: utf-8 -*-
"""S5a 姓名锚点：从台词里抽「我叫X / 我是X」，绑定到对应格。

不依赖视觉框的命名入口：
- OCR 给出确凿台词与位置；
- 台词落在哪一格，就把名字锚到那一格；
- 后续用该格的人物外观描述把 unknown_N 变成真名。

收严规则：
- `我叫X` 直接采纳（自报家门最可靠）；
- `我是X` 只有当 X 在人物卡名单里才采纳（否则「如果我是师父」会误判）；
- 同一 (页码, 格, 名字) 去重。
"""
import argparse
import json
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')
OUT = os.path.join(ROOT, 'data', 'anchors.jsonl')

STOP = {'你们', '什么', '不知', '自己', '他们', '我们', '一个', '这个', '那个',
        '师父', '师傅', '朋友', '妖怪', '人类'}


def roster_names():
    d = json.load(open(ROSTER, encoding='utf-8'))
    s = set()
    for c in d['chars']:
        s.add(c['name'])
        for a in c.get('alias') or []:
            s.add(a)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter')
    a = ap.parse_args()

    known = roster_names()
    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    if a.chapter:
        rows = [r for r in rows if a.chapter in r['chapter']]

    found, seen = [], set()
    for r in rows:
        for pn in r['panels']:
            for b in pn.get('bubbles') or []:
                t = (b.get('text') or '').replace(' ', '').replace('·', '').replace('…', '')
                cand = []
                for m in re.finditer(r'我叫([\u4e00-\u9fa5]{2,4})', t):
                    cand.append((m.group(1), 'self_intro'))
                for m in re.finditer(r'我是([\u4e00-\u9fa5]{2,4})', t):
                    nm = m.group(1)
                    if nm in known:
                        cand.append((nm, 'self_intro_known'))
                for nm, kind in cand:
                    if nm in STOP or len(nm) < 2:
                        continue
                    key = (r['page'], pn.get('id'), nm)
                    if key in seen:
                        continue
                    seen.add(key)
                    found.append({
                        'page': r['page'], 'chapter': r['chapter'],
                        'panel': pn.get('id'), 'name': nm, 'kind': kind,
                        'evidence': b.get('text'),
                        'chars': [c.get('name') for c in (pn.get('chars') or [])][:4],
                        'appearance': [(c.get('appearance') or '')[:60]
                                       for c in (pn.get('chars') or [])][:3],
                    })

    # 覆盖写：锚点会随收严规则变化，累积会造成脏数据
    old = []
    if os.path.exists(OUT):
        old = [json.loads(l) for l in open(OUT, encoding='utf-8')]
    keep = {(x['page'], x['panel'], x['name']) for x in old}
    merged = old + [x for x in found if (x['page'], x['panel'], x['name']) not in keep]
    with open(OUT, 'w', encoding='utf-8') as f:
        for x in merged:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')

    print('本次锚点 %d 条（累计 %d）' % (len(found), len(merged)))
    for x in found:
        print('  p%-4d 格%-3s %-6s ← 「%s」' % (x['page'], x['panel'], x['name'], x['evidence'][:26]))


if __name__ == '__main__':
    sys.exit(main())
