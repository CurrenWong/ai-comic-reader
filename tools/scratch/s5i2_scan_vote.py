# -*- coding: utf-8 -*-
"""S5i-v2 单人扫描（多种子投票版）。

教训：代表图（种子）质量决定一切。v1 用「页数最多」选代表，结果拿到一张侧脸暗图，
      连已收录的页都判成"不是同一人"。
v2 做法：
  1. 从该人物所有头里挑 3 张「最清晰」的当种子（大、正、亮、接近方形）；
  2. 每个候选与 3 张种子逐一比对，≥2 票才算命中；
  3. 先跑「已收录页」当校准集，给出通过率，再看新发现。
"""
import argparse
import json
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402
from step07_head_clusters import hair_hist, dist  # noqa: E402

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
HEADS = os.path.join(ROOT, 'data', 'heads.jsonl')

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是同一个人（同一作品、同一画风；可能有角度、表情、明暗差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "一两个特征说明理由"}

依据优先级：发型结构（分缝、刘海、扎法、发髻位置、鬓角）＞ 发色 ＞ 瞳色/眼型 ＞ 固定配饰。
只因为"都是深蓝长发女性"就判 true 是错的。
注意：夜景里整体偏暗，不要把亮度差当成发色不同；反过来，侧脸/背影信息不足时应判 false。"""


def quality(path):
    """清晰度启发式：面积、亮度、长宽比、对比度。"""
    im = Image.open(path).convert('RGB')
    w, h = im.size
    px = list(im.resize((32, 32)).convert('L').getdata())
    mean = sum(px) / len(px)
    var = sum((p - mean) ** 2 for p in px) / len(px)
    ratio = max(w, h) / max(1, min(w, h))
    score = (w * h) ** 0.5 * 0.01 + min(mean, 200) / 200 * 1.0 + min(var, 2000) / 2000 * 1.5
    if ratio > 1.8:
        score -= 1.0
    return score


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', default='Q01')
    ap.add_argument('--top', type=int, default=18)
    ap.add_argument('--thr', type=float, default=0.95)
    a = ap.parse_args()

    G = json.load(open(GRAPH, encoding='utf-8'))
    person = next(p for p in G['persons'] if p['id'] == a.pid)
    known = set(person['pages'])
    members = person['members']

    seeds = sorted(members, key=lambda f: -quality(os.path.join(ROOT, f)))[:3]
    print('%s 成员 %d 张，选 3 张作种子：' % (a.pid, len(members)))
    for s in seeds:
        print('   %s  q=%.2f' % (s, quality(os.path.join(ROOT, s))))

    heads = []
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            h = dict(h)
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            heads.append(h)

    sh = [hair_hist(s) for s in seeds]
    cand = []
    for h in heads:
        if h['file'] in members:
            continue
        d = min(dist(x, hair_hist(h['file'])) for x in sh)
        cand.append((d, h))
    cand.sort(key=lambda t: t[0])
    cand = [c for c in cand if c[0] < a.thr]

    calib = [c for c in cand if c[1]['page'] in known][:8]
    fresh = [c for c in cand if c[1]['page'] not in known][:a.top]
    picks = calib + fresh
    print('校准 %d 张（已收录页）+ 新候选 %d 张' % (len(calib), len(fresh)))

    results = []
    for d, h in picks:
        votes = 0
        bas = []
        for s in seeds:
            try:
                txt, _ = vlm.ask_imgs([os.path.join(ROOT, s), os.path.join(ROOT, h['file'])],
                                      PROMPT, max_tokens=280, temperature=0.0, json_only=True)
                r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                if r.get('same') and (r.get('conf') or 0) >= 0.8:
                    votes += 1
                bas.append((r.get('conf') or 0, (r.get('basis') or '')[:26]))
            except Exception:
                bas.append((0, 'ERR'))
        hit = votes >= 2
        tag = 'KNOWN' if h['page'] in known else 'NEW'
        print('  %-5s p%-4d votes=%d %s %s' % (tag, h['page'], votes,
                                               'HIT ' if hit else 'miss',
                                               bas[0][1] if bas else ''))
        results.append({'page': h['page'], 'panel': h['panel'], 'key': h['key'],
                        'votes': votes, 'hit': hit, 'was_known': h['page'] in known,
                        'basis': bas})

    cal = [r for r in results if r['was_known']]
    new = [r for r in results if not r['was_known']]
    print('\n校准集通过率 %d/%d ｜ 新候选命中 %d/%d'
          % (sum(r['hit'] for r in cal), len(cal), sum(r['hit'] for r in new), len(new)))
    json.dump({'pid': a.pid, 'seeds': seeds, 'results': results},
              open(os.path.join(ROOT, 'data', 'scan2_%s.json' % a.pid), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)


if __name__ == '__main__':
    sys.exit(main())
