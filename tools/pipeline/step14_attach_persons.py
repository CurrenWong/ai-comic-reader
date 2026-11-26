# -*- coding: utf-8 -*-
"""S6b 把人物编号接回格子（含弱匹配补全）。

强匹配：头文件本身是该人物的成员（来自人工/模型确认过的合并）。
弱匹配：头未归属时，按「同发色 + 头发直方图最近 + 距离 < 阈值」指派，打 weak 标记。
输出 data/panels.jsonl：pn['persons']（强）、pn['persons_weak']（弱）
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

from step07_head_clusters import hair_hist, dist, hair_of  # noqa: E402


PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()
GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
WEAK_THR = 0.20


def main():
    graph = json.load(open(GRAPH, encoding='utf-8'))
    persons = graph['persons']
    head2pid = {}
    for p in persons:
        for f in p['members']:
            head2pid[f] = p['id']

    # 每个人物的代表直方图 + 发色
    reps = []
    for p in persons:
        try:
            reps.append({'id': p['id'], 'hist': hair_hist(p['rep']),
                         'hair': hair_of(p['rep_desc'])})
        except Exception:
            pass
    print('人物 %d ｜ 已知成员头 %d ｜ 代表直方图 %d' % (len(persons), len(head2pid), len(reps)))

    strong, weak = {}, {}
    n_weak = 0
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            key = (r['page'], str(r['panel']))
            pid = head2pid.get(h['file'])
            if pid:
                strong.setdefault(key, set()).add(pid)
                continue
            try:
                hh = hair_hist(h['file'])
            except Exception:
                continue
            hair = hair_of(h.get('desc'))
            best, bd = None, 9.9
            for rp in reps:
                if hair != '-' and rp['hair'] != '-' and hair != rp['hair']:
                    continue
                d = dist(hh, rp['hist'])
                if d < bd:
                    best, bd = rp['id'], d
            if best and bd < WEAK_THR:
                weak.setdefault(key, set()).add(best)
                n_weak += 1

    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    s_pan = w_pan = 0
    for row in rows:
        for pn in row['panels']:
            key = (row['page'], str(pn.get('id')))
            s = sorted(strong.get(key, set()))
            w = sorted(weak.get(key, set()) - set(s))
            pn['persons'] = s
            pn['persons_weak'] = w
            if s:
                s_pan += 1
            if s or w:
                w_pan += 1
        row['page_persons'] = sorted({p for (pg, _), ps in strong.items() if pg == row['page'] for p in ps})

    with open(PANELS, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    tot = sum(len(r['panels']) for r in rows)
    print('弱匹配头 %d' % n_weak)
    print('格 %d ｜ 强匹配 %d (%.0f%%) ｜ 含弱匹配 %d (%.0f%%)'
          % (tot, s_pan, 100 * s_pan / tot, w_pan, 100 * w_pan / tot))


if __name__ == '__main__':
    sys.exit(main())
