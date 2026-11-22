# -*- coding: utf-8 -*-
"""把指定 pid 的代表头，与已确认人物的种子逐一比对，判断归属。

用法：python tools/util/assign_check.py Q09,Q07,Q02,Q17
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402
from step07_head_clusters import hair_hist, dist  # noqa: E402


G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
UN = json.load(open(os.path.join(ROOT, 'data', 'user_names.json'), encoding='utf-8'))

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：是不是同一个人（同一作品、同一画风；可能有角度、年龄、装扮、明暗差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "发型结构/发色/瞳色/配饰的具体依据"}

同一角色在不同年龄或换装时可以判 true，但必须指出共享的稳定特征（如耳饰、瞳色、发际线）。
只因为"都是黑发"就判 true 是错的。"""


def main():
    targets = sys.argv[1].split(',')
    seeds = {}
    for name, info in UN.items():
        members = []
        for pid in info.get('pids') or []:
            members += by[pid]['members']
        if not members:                       # 玄离这类只靠规则筛出的
            rp = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
            if os.path.exists(rp):
                rd = json.load(open(rp, encoding='utf-8'))
                members = [h['file'] for h in rd.get('hits') or []][:6]
        if members:
            seeds[name] = members[:3]

    for pid in targets:
        p = by[pid]
        print('\n%s  %s' % (pid, (p['rep_desc'] or '')[:44]))
        best = (None, 0)
        for name, ss in seeds.items():
            votes = 0
            basis = ''
            for s in ss:
                try:
                    txt, _ = vlm.ask_imgs([os.path.join(ROOT, s), os.path.join(ROOT, p['rep'])],
                                          PROMPT, max_tokens=260, temperature=0.0, json_only=True)
                    r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                    if r.get('same') and (r.get('conf') or 0) >= 0.8:
                        votes += 1
                        basis = basis or (r.get('basis') or '')[:34]
                except Exception:
                    pass
            print('    vs %-4s %d/%d  %s' % (name, votes, len(ss), basis))
            if votes > best[1]:
                best = (name, votes)
        print('    → 最可能：%s' % (best[0] if best[1] >= 2 else '都不是（新人）'))


if __name__ == '__main__':
    main()
