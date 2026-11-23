# -*- coding: utf-8 -*-
"""体检：拟并入清凝的 41 个簇，其页面与清凝已确认页的重合度。

重合高 → 佐证确实是清凝（她在这些页出现）；重合 0 → 可疑，可能是别的黑发角色。
"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
pg = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    rec = json.loads(line)
    for h in rec['heads']:
        pg.setdefault(h['file'], int(rec['page']))
cl = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
plan = json.load(open('data/tmp/cleanup_plan.json', encoding='utf-8'))

qing = {pg[f] for f in pf['清凝'] if f in pg}
print('清凝已确认：%d 页' % len(qing))

tot = hit = 0
rows = []
for a in plan['add_clusters']:
    if a['to'] != '清凝':
        continue
    ps = {pg[f] for f in cl[a['cluster']]['files'] if f in pg}
    h = len(ps & qing)
    tot += len(ps)
    hit += h
    rows.append((a['cluster'], len(ps), h))

print('拟并入 41 簇：共 %d 页，其中 %d 页与清凝已知页重合（%.0f%%）'
      % (tot, hit, hit / max(1, tot) * 100))
zero = [r for r in rows if r[2] == 0]
print('完全不重合的簇：%d 个' % len(zero))
for c, n, h in zero:
    print('  %s  页数%d  重合%d  %s' % (c, n, h, cl[c]['descs'][0][:30]))
