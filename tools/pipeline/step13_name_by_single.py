# -*- coding: utf-8 -*-
"""S5j 用「单头格 + 台词里的名字」给人物命名（便宜、可解释）。

规则（保守，宁可少标）：
A. 台词含「我叫X / 我是X」→ 该格唯一头 = X；
B. 该格只有 1 个头，且台词里出现人物卡中的名字 X（且台词不长）→ 该头记 X，标 low；
C. 该格只有 1 个头，且是「X！」这类单独呼喊 → 记 X，标 low。

输出 data/head_names.json：head文件 → {name, source, page, panel, evidence}
"""
import sys
import json
import os
import re
from collections import Counter


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')
OUT = os.path.join(ROOT, 'data', 'head_names.json')

STOP = {'你们', '什么', '自己', '他们', '我们', '一个', '这个', '那个', '师父', '先生',
        '大人', '姑娘', '公子', '小子', '家伙'}


def main():
    roster = json.load(open(ROSTER, encoding='utf-8'))['chars']
    names = set()
    for c in roster:
        names.add(c['name'])
        names.update(c.get('alias') or [])
    names = {n for n in names if 2 <= len(n) <= 4} - STOP

    panel_heads = {}
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        panel_heads[(r['page'], str(r['panel']))] = [h['file'] for h in r['heads']]

    out = {}
    stat = Counter()
    for line in open(PANELS, encoding='utf-8'):
        r = json.loads(line)
        for pn in r['panels']:
            key = (r['page'], str(pn.get('id')))
            hs = panel_heads.get(key) or []
            dlg = (pn.get('dialogue') or '').strip()
            if not dlg:
                continue
            # 章末文字/标题不入内（"第二十六话无限完"这类会把章节名当人名）
            if re.search(r'第[一二三四五六七八九十百零〇\d]+话', dlg) or dlg.endswith(('完', '待续')):
                continue
            hit = None
            m = re.search(r'我叫([\u4e00-\u9fa5]{2,4})', dlg)
            if m and m.group(1) not in STOP:
                hit, src = m.group(1), 'self_intro'
            elif len(hs) == 1:
                found = [n for n in names if n in dlg]
                if len(found) == 1:
                    n0 = found[0]
                    # 只在"被喊"的位置才算：句首/句尾/后面跟标点
                    ok = (dlg.startswith(n0) or dlg.rstrip('！!…').endswith(n0)
                          or re.search(re.escape(n0) + r'[！!，,。？?…]', dlg))
                    if ok:
                        hit, src = n0, 'vocative_single'
                elif len(dlg) <= 6:
                    call = re.match(r'^([\u4e00-\u9fa5]{2,4})[！!？?…]', dlg)
                    if call and call.group(1) in names:
                        hit, src = call.group(1), 'call_single'
            if not hit or not hs:
                continue
            # 单头格：直接标；多头格只有 self_intro 才能标（自报家门的格子里通常是自己）
            if len(hs) == 1 or src == 'self_intro':
                f = hs[0]
                if f not in out:
                    out[f] = {'name': hit, 'source': src, 'page': r['page'],
                              'panel': pn.get('id'), 'evidence': dlg[:40]}
                    stat[src] += 1

    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('已命名头 %d 个' % len(out))
    print('来源分布', dict(stat))
    c = Counter(v['name'] for v in out.values())
    print('人名分布 top10', c.most_common(10))
    for k, v in list(out.items())[:6]:
        print('  %-26s %-5s %-8s %s' % (k, v['name'], v['source'], v['evidence'][:22]))


if __name__ == '__main__':
    main()
