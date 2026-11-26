# -*- coding: utf-8 -*-
"""可复现性对照：当年 heads_full.jsonl（=heads_v4 的逐格记录） vs 我刚才用同脚本重跑的结果。"""
import io
import json
import os
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
PAGES = {48, 236, 718, 875, 957}


def load(p):
    by = {}
    for line in io.open(p, encoding='utf-8'):
        r = json.loads(line)
        if int(r['page']) in PAGES:
            by['%d_%s' % (r['page'], r['panel'])] = r
    return by


orig = load('data/tmp/heads_full.jsonl')
new = load('data/tmp/pilot5_heads_yolo.jsonl')
print('=== 逐格对照（原跑 vs 本次重跑）===')
print('%-10s %-28s %-28s %s' % ('格', '原跑 n_cand/通过', '本次 n_cand/通过', '原跑头文件'))
keys = sorted(orig, key=lambda k: (int(k.split('_')[0]), k))
tc = th = nc = nh = 0
same_files = 0
for k in keys:
    o, n = orig[k], new.get(k)
    oc = [h['file'].split('/')[-1] for h in o['heads']]
    ncs = [h['file'].split('/')[-1] for h in (n['heads'] if n else [])]
    tc += o['n_cand']; th += len(o['heads'])
    if n:
        nc += n['n_cand']; nh += len(n['heads'])
    if oc == ncs:
        same_files += 1
    print('%-10s %-28s %-28s %s' % (k, '%d / %d' % (o['n_cand'], len(o['heads'])),
                                    ('%d / %d' % (n['n_cand'], len(n['heads']))) if n else '（缺）',
                                    ' '.join(oc) if len(oc) <= 3 else '%s…(%d)' % (oc[0], len(oc))))
print('\n总计：原跑 候选 %d / 通过 %d ｜ 本次 候选 %d / 通过 %d ｜ 文件名序列完全一致 %d/%d 格'
      % (tc, th, nc, nh, same_files, len(keys)))

# 当年这批文件还在不在 heads_v4
H4 = 'chars/temp/heads_v4'
v4 = set(os.listdir(H4))
miss = [f for k in keys for f in new.get(k, {'heads': []})['heads']
        if os.path.basename(f['file']) not in v4]
print('本次重跑的头图文件里，不在正式 heads_v4 的：%d 个' % len(miss))

# 页级：heads_v4 该 5 页有多少张
cnt = defaultdict(int)
for f in v4:
    if f[:4].isdigit() and int(f[:4]) in PAGES:
        cnt[int(f[:4])] += 1
print('正式 heads_v4 这 5 页张数：%s 合计 %d' % (dict(sorted(cnt.items())), sum(cnt.values())))
py = defaultdict(int)
for k in new:
    py[int(k.split('_')[0])] += len(new[k]['heads'])
print('本次重跑这 5 页张数：%s 合计 %d' % (dict(sorted(py.items())), sum(py.values())))
json.dump({'orig_heads': th, 'new_heads': nh, 'same_file_seq': same_files, 'panels': len(keys)},
          io.open('data/tmp/pilot5_yolo_repro.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
