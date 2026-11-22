# -*- coding: utf-8 -*-
"""S5h 分组合并：把同桶的代表人物一起给模型，让它直接给分组。

比两两比对便宜一个量级：一个桶一次调用，而不是 C(n,2) 次。
输入 data/person_graph.json → 输出 data/person_graph2.json
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import vlm  # noqa: E402

SRC = os.environ.get('SRC', os.path.join(ROOT, 'data', 'person_graph.json'))
OUT = os.environ.get('OUT', os.path.join(ROOT, 'data', 'person_graph2.json'))
MAXIMG = 6

PROMPT = """下面依次是 %(n)d 张人物头部特写，编号 %(labels)s（同一部漫画，不同场景）。

请把它们按「是不是同一个人」分组。

只输出 JSON：
{"groups": [["A","C"], ["B"], ["D","E","F"]], "notes": "简短说明"}

判断优先级：发型结构（分缝、刘海、扎法、发髻位置、鬓角）＞ 发色 ＞ 瞳色/眼型 ＞ 固定配饰。
判为同一人需要发型结构一致；只是"都是黑发男性/都是深蓝长发女性"不算。
每个人必须且只能出现在一个组里。只输出 JSON。"""


def main():
    D = json.load(open(SRC, encoding='utf-8'))
    persons = D['persons']
    print('输入人物', len(persons))

    buckets = {}
    for p in persons:
        buckets.setdefault((p['hair'], p['style']), []).append(p)

    groups_out = []     # 合并后的组：每项是 persons 列表
    calls = 0
    for key, ps in sorted(buckets.items(), key=lambda t: -len(t[1])):
        if len(ps) < 2:
            groups_out += [[p] for p in ps]
            continue
        ps = sorted(ps, key=lambda p: (-p['n_chapters'], -len(p['pages'])))
        chunk = ps[:MAXIMG]
        rest = ps[MAXIMG:]
        letters = [chr(65 + i) for i in range(len(chunk))]
        paths = [os.path.join(ROOT, p['rep']) for p in chunk if os.path.exists(os.path.join(ROOT, p['rep']))]
        if len(paths) != len(chunk):
            print('  跳过桶 %s（缺图）' % (key,))
            groups_out += [[p] for p in ps]
            continue
        prompt = PROMPT % {'n': len(chunk), 'labels': '/'.join(letters)}
        try:
            txt, u = vlm.ask_imgs(paths, prompt, max_tokens=600, temperature=0.0, json_only=True)
            calls += 1
            d = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
        except Exception as ex:
            print('  桶 %s 调用失败 %s' % (key, str(ex)[:60]))
            groups_out += [[p] for p in ps]
            continue
        gl = d.get('groups') or []
        idx_map = {}
        for g in gl:
            members = [chunk[ord(x) - 65] for x in g if isinstance(x, str) and 'A' <= x <= 'Z'
                       and 0 <= ord(x) - 65 < len(chunk)]
            if members:
                idx_map[tuple(m['id'] for m in members)] = members
        used = {m['id'] for ms in idx_map.values() for m in ms}
        merged = list(idx_map.values())
        merged += [[p] for p in chunk if p['id'] not in used]
        merged += [[p] for p in rest]
        print('  桶 %-12s %d 人 → %d 组  %s' % (str(key), len(ps), len(merged),
                                               (d.get('notes') or '')[:30]))
        groups_out += merged

    # 合并成员
    out = []
    for i, g in enumerate(groups_out, 1):
        pages, chapters, members, evidence = set(), [], [], []
        for p in g:
            pages.update(p['pages'])
            chapters += p['chapters']
            members += p['members']
            evidence += p.get('evidence') or []
        rep = max(g, key=lambda p: len(p['pages']))
        out.append({'id': 'Q%02d' % i, 'hair': rep['hair'], 'style': rep['style'],
                    'rep': rep['rep'], 'rep_desc': rep['rep_desc'],
                    'members': members, 'chapters': sorted(set(chapters)),
                    'pages': sorted(pages), 'n_chapters': len(set(chapters)),
                    'evidence': evidence[:8]})
    out.sort(key=lambda p: (-p['n_chapters'], -len(p['pages'])))
    for i, p in enumerate(out, 1):
        p['id'] = 'Q%02d' % i
    json.dump({'calls': calls + D.get('calls', 0), 'persons': out},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print('\n分组调用 %d 次；人物 %d → %d' % (calls, len(persons), len(out)))
    for p in out[:16]:
        print('  %-4s %2d章 %3d页  %s' % (p['id'], p['n_chapters'], len(p['pages']),
                                          (p['rep_desc'] or '')[:44]))


if __name__ == '__main__':
    sys.exit(main())
