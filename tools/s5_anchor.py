# -*- coding: utf-8 -*-
"""S5a 姓名锚点：从台词里抽「我叫X / 我是X」，绑定到对应格。

这是不依赖视觉框的人物命名办法：
- OCR 给出确凿台词与位置；
- 台词落在哪一格，就把名字锚到那一格；
- 后续用「该格人物外观描述」与该锚点比对，逐步把 unknown_N 变成真名。

输出 data/anchors.jsonl
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
OUT = os.path.join(ROOT, 'data', 'anchors.jsonl')

PATTERNS = [
    (r'我叫([\u4e00-\u9fa5]{2,4})', 'self_intro'),
    (r'我是([\u4e00-\u9fa5]{2,3})(?:[，。！？]|$)', 'self_intro'),
    (r'我[，、]?叫([\u4e00-\u9fa5]{2,4})', 'self_intro'),
]
# 常见非人名的排除词
STOP = {'你们', '什么', '不知', '自己', '他们', '我们', '一个', '这个', '那个'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter')
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    if a.chapter:
        rows = [r for r in rows if a.chapter in r['chapter']]

    found = []
    for r in rows:
        for pn in r['panels']:
            for b in pn.get('bubbles') or []:
                t = (b.get('text') or '').replace(' ', '')
                for pat, kind in PATTERNS:
                    for m in re.finditer(pat, t):
                        nm = m.group(1)
                        if nm in STOP or len(nm) < 2:
                            continue
                        found.append({
                            'page': r['page'], 'chapter': r['chapter'],
                            'panel': pn.get('id'), 'name': nm, 'kind': kind,
                            'evidence': b.get('text'),
                            'chars': [c.get('name') for c in (pn.get('chars') or [])][:4],
                            'appearance': [(c.get('appearance') or '')[:60]
                                           for c in (pn.get('chars') or [])][:3],
                        })

    with open(OUT, 'a', encoding='utf-8') as f:
        for x in found:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')

    print('锚点 %d 条' % len(found))
    for x in found:
        print('  p%-4d 格%-3s %-4s ← 「%s」' % (x['page'], x['panel'], x['name'], x['evidence'][:24]))


if __name__ == '__main__':
    sys.exit(main())
