# -*- coding: utf-8 -*-
"""S6d 把人物姓名挂到每一格：panel → char_names[]

名字来源（都在 data/user_names.json 里定过）：
  pids 的成员头 / extra_members / 规则命中(rule_<名>.json) / 台词证据(head_names.json)
输出：data/panels.jsonl 的 pn['char_names']、row['page_chars']
"""
import sys
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()
UN = os.path.join(ROOT, 'data', 'user_names.json')
ALIAS = {'李清凝': '清凝'}


def main():
    un = json.load(open(UN, encoding='utf-8'))
    file2name = {}

    for name, info in un.items():
        for f in info.get('extra_members') or []:
            file2name[f] = name

    g = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
    by = {p['id']: p for p in g['persons']}
    for name, info in un.items():
        for pid in info.get('pids') or []:
            for f in by[pid]['members']:
                file2name[f] = name

    for name in un:
        rp = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
        if os.path.exists(rp):
            for h in json.load(open(rp, encoding='utf-8')).get('hits') or []:
                file2name.setdefault(h['file'], name)

    hn = os.path.join(ROOT, 'data', 'head_names.json')
    if os.path.exists(hn):
        for f, v in json.load(open(hn, encoding='utf-8')).items():
            file2name.setdefault(f, ALIAS.get(v['name'], v['name']))

    # page,panel → 名字集合
    pp = defaultdict(set)
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            nm = file2name.get(h['file'])
            if nm:
                pp[(r['page'], str(r['panel']))].add(nm)

    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    hit = 0
    for r in rows:
        for pn in r['panels']:
            names = sorted(pp.get((r['page'], str(pn.get('id'))), set()))
            pn['char_names'] = names
            if names:
                hit += 1
        r['page_chars'] = sorted({n for (pg, _), ns in pp.items() if pg == r['page'] for n in ns})
    with open(PANELS, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    tot = sum(len(r['panels']) for r in rows)
    named_rows = sum(1 for r in rows if r['page_chars'])
    print('文件→名字映射 %d 张头' % len(file2name))
    print('格 %d ｜ 有姓名的格 %d (%.0f%%) ｜ 有姓名的页 %d/%d'
          % (tot, hit, 100 * hit / tot, named_rows, len(rows)))
    from collections import Counter

    c = Counter(n for s in pp.values() for n in s)
    print('姓名分布', c.most_common())


if __name__ == '__main__':
    main()
