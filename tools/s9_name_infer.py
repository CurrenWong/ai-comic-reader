# -*- coding: utf-8 -*-
"""S9 用台词反推人名：谁和谁同格，台词里叫了谁。

信号（按强度）：
1. 章节标题里出现的人名（强，但只说明该章主角之一）
2. 同格台词里被叫到的人名（强：说话人在跟对方说话）
3. 全章台词里被叫到的人名（弱）

输出 data/person_names.json：每个 pid 的候选名 + 证据计数
"""
import json
import os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')
GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
OUT = os.path.join(ROOT, 'data', 'person_names.json')

# 称呼型线索：这些词紧邻的对象更可能是被叫的人
ADDR = ['你', '先生', '大人', '师父', '师傅', '姑娘', '公子', '老君']


def main():
    roster = json.load(open(ROSTER, encoding='utf-8'))['chars']
    names = []
    for c in roster:
        names.append(c['name'])
        names += c.get('alias') or []
    names = sorted({n for n in names if 2 <= len(n) <= 4}, key=len, reverse=True)

    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    graph = json.load(open(GRAPH, encoding='utf-8'))

    # 章 → 该章全部台词
    ch_text = defaultdict(str)
    for r in rows:
        for pn in r['panels']:
            ch_text[r['chapter']] += (pn.get('dialogue') or '')

    score = defaultdict(Counter)   # pid -> name -> 分
    panels_of = defaultdict(list)
    for r in rows:
        for pn in r['panels']:
            pids = (pn.get('persons') or []) + (pn.get('persons_weak') or [])
            if not pids:
                continue
            dlg = pn.get('dialogue') or ''
            for pid in set(pids):
                panels_of[pid].append((r['page'], pn.get('id'), dlg))
                for n in names:
                    if n in dlg:
                        score[pid][n] += 3          # 同格台词
        for pid in {p for pn in r['panels'] for p in (pn.get('persons') or [])}:
            for n in names:
                if n in r['chapter']:
                    score[pid][n] += 4          # 章节标题

    # 章节标题/全章台词补充
    for p in graph['persons']:
        pid = p['id']
        for ch in set(p['chapters']):
            for n in names:
                if n in ch:
                    score[pid][n] += 6
                elif n in ch_text.get(ch, ''):
                    score[pid][n] += 1

    out = []
    for p in graph['persons']:
        pid = p['id']
        cand = score[pid].most_common(4)
        out.append({
            'id': pid, 'n_chapters': p['n_chapters'], 'pages': len(p['pages']),
            'desc': p['rep_desc'], 'rep': p['rep'],
            'candidates': [{'name': n, 'score': s} for n, s in cand],
            'best': cand[0][0] if cand else None,
        })
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    for x in out[:16]:
        c = '、'.join('%s(%d)' % (y['name'], y['score']) for y in x['candidates'][:3]) or '无线索'
        print('  %-4s %2d章/%3d页  %-22s → %s' % (x['id'], x['n_chapters'], x['pages'],
                                                (x['desc'] or '')[:22], c))
    print('->', OUT)


if __name__ == '__main__':
    main()
