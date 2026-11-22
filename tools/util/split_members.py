# -*- coding: utf-8 -*-
"""逐个成员判断：某个簇里哪些头属于目标人物（其余为混入者）。

用法：python tools/util/split_members.py --pid Q02 --to 清凝
"""
import argparse
import json
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402

G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
UN = json.load(open(os.path.join(ROOT, 'data', 'user_names.json'), encoding='utf-8'))

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是同一个人？只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "发型/发色/瞳色/耳饰的具体依据"}

注意同一作品里可能有多个相似角色，请重点区分：发色深浅、瞳色、发型结构、配饰。"""


def seeds_of(name, k=3):
    info = UN.get(name) or {}
    files = []
    for pid in info.get('pids') or []:
        files += by[pid]['members']
    rp = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
    if not files and os.path.exists(rp):
        files = [h['file'] for h in json.load(open(rp, encoding='utf-8')).get('hits') or []]
    return files[:k]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', required=True)
    ap.add_argument('--to', required=True)
    a = ap.parse_args()
    seeds = seeds_of(a.to)
    print('%s vs %s（种子 %d 张）' % (a.pid, a.to, len(seeds)))
    p = by[a.pid]
    keep = []
    for f in p['members']:
        votes, why = 0, ''
        for s in seeds:
            try:
                txt, _ = vlm.ask_imgs([os.path.join(ROOT, s), os.path.join(ROOT, f)], PROMPT,
                                      max_tokens=260, temperature=0.0, json_only=True)
                r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                if r.get('same') and (r.get('conf') or 0) >= 0.75:
                    votes += 1
                    why = why or (r.get('basis') or '')[:40]
            except Exception:
                pass
        tag = '属于' + a.to if votes >= 2 else '不是'
        print('  %-30s %d/%d  %s  %s' % (os.path.basename(f), votes, len(seeds), tag, why))
        if votes >= 2:
            keep.append(f)
    json.dump({'pid': a.pid, 'target': a.to, 'keep': keep, 'drop': [f for f in p['members'] if f not in keep]},
              open(os.path.join(ROOT, 'data', 'split_%s.json' % a.pid), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('\n判定属于 %s 的头 %d 个' % (a.to, len(keep)))


if __name__ == '__main__':
    main()
