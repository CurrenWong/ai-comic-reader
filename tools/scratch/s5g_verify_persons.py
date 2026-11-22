# -*- coding: utf-8 -*-
"""S5g 人物收敛：把 204 个「章节人物槽位」验成真实人数。

策略（省调用）：
- 按章序处理槽位；每个槽位只在「发色相同或未知」的已有代表人物里，按直方图取前 2 个候选；
- 两个候选各做一次两两验证（模型判同人 + 给理由）；
- 命中即并入，否则新建人物；
- 同章同一格互斥：同章槽位本身已是不同簇，不再单独判断。

输出 data/person_graph.json + 控制台结果
"""
import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402
from step07_head_clusters import hair_hist, dist  # noqa: E402

CASTS = os.path.join(ROOT, 'data', 'casts.json')
OUT = os.path.join(ROOT, 'data', 'person_graph.json')

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是同一个人（同一部作品、同一画风，可能有角度、表情、光照差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "一两个特征说明理由"}

判断优先级：发型结构（分缝、刘海、扎法、鬓角、发髻位置）＞ 发色 ＞ 眼神/瞳色 ＞ 固定配饰（耳环/额饰/发绳）。
判 false 的情形：只是"都是黑发男性/都是深蓝长发女性"这类粗特征相同，但发型结构不同。
注意：同一人物在不同场景可能有更亮或更暗的打光，发色允许有一档偏差。"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-calls', type=int, default=450)
    ap.add_argument('--cand', type=int, default=2)
    ap.add_argument('--thr', type=float, default=0.32)
    a = ap.parse_args()

    D = json.load(open(CASTS, encoding='utf-8'))
    casts = sorted(D['casts'], key=lambda c: (c.get('vol') or 0, c['chapter']))

    persons = []
    calls = 0
    t0 = time.time()

    for c in casts:
        for m in c['cast']:
            if calls >= a.max_calls:
                break
            h = hair_hist(m['rep'])
            # 候选：发色相同或未知
            cand = []
            for p in persons:
                if p['hair'] not in (m['hair'], '-') and m['hair'] != '-':
                    continue
                cand.append((dist(h, p['hist']), p))
            cand.sort(key=lambda t: t[0])
            cand = [x for x in cand if x[0] < a.thr][:a.cand]

            merged = False
            for d, p in cand:
                if calls >= a.max_calls:
                    break
                try:
                    txt, _ = vlm.ask_imgs([os.path.join(ROOT, m['rep']),
                                           os.path.join(ROOT, p['rep'])],
                                          PROMPT, max_tokens=300, temperature=0.0,
                                          json_only=True)
                    calls += 1
                    r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                except Exception as ex:
                    print('  ! 调用失败', str(ex)[:60])
                    continue
                same, conf = bool(r.get('same')), float(r.get('conf') or 0)
                if same and conf >= 0.8:
                    p['members'].append(m['rep'])
                    p['chapters'].append(c['chapter'])
                    p['pages'].update(m['pages'])
                    p['evidence'].append({'chapter': c['chapter'], 'conf': conf,
                                          'basis': r.get('basis'), 'd': round(d, 3)})
                    print('  = %-9s ← %-8s conf=%.2f %s' % (p['id'], c['chapter'][:7], conf,
                                                            (r.get('basis') or '')[:40]))
                    merged = True
                    break
            if not merged:
                pid = 'P%02d' % (len(persons) + 1)
                persons.append({'id': pid, 'hair': m['hair'], 'style': m['style'],
                                'rep': m['rep'], 'rep_desc': m['rep_desc'], 'hist': h,
                                'members': [m['rep']], 'chapters': [c['chapter']],
                                'pages': set(m['pages']), 'evidence': []})
                print('  + %-9s 新建（%s/%s）%s' % (pid, m['hair'], m['style'],
                                                   (m['rep_desc'] or '')[:30]))
        if calls >= a.max_calls:
            print('达到调用上限')
            break

    for p in persons:
        p['pages'] = sorted(p['pages'])
        p['n_chapters'] = len(set(p['chapters']))
    persons.sort(key=lambda p: (-p['n_chapters'], -len(p['pages'])))
    json.dump({'calls': calls, 'persons': persons}, open(OUT, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    print('\n调用 %d 次，用时 %.1f 分钟' % (calls, (time.time() - t0) / 60))
    print('槽位 → 人物：%d → %d' % (sum(len(c['cast']) for c in casts), len(persons)))
    print('\n主要人物：')
    for p in persons[:14]:
        print('  %-4s %2d章 %3d页  %s' % (p['id'], p['n_chapters'], len(p['pages']),
                                          (p['rep_desc'] or '')[:44]))


if __name__ == '__main__':
    sys.exit(main())
