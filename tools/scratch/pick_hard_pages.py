# -*- coding: utf-8 -*-
"""数据驱动地选"最难"的 5 页做解读：人多 + 格多 + 有具名角色 + 跨卷分布，排除已跑过的 5 页。"""
import io
import json
import os
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
DONE = {48, 236, 718, 875, 957}
FIVE = {'清凝', '老君', '无限', '玄离', '明王'}

idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
pn_named = defaultdict(set)
pn_cnt = defaultdict(int)
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    pg = None
    for part in str(r.get('file') or '').replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    if pg is None:
        continue
    for pn in ((r.get('vlm') or {}).get('panels') or []):
        pn_cnt[pg] += 1
        for c in (pn.get('chars') or []):
            nm = str(c.get('name') or '')
            if nm and not nm.startswith('unknown'):
                pn_named[pg].add(nm)
heads = defaultdict(int)
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    heads[r['page']] += len(r.get('heads') or [])
# 该页是否含五人（用面板具名）
# 台词行数（OCR）
nlines = defaultdict(int)
for l in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(l)
    nlines[r['page']] = len(r.get('lines') or [])

cand = []
for pg in idx:
    if pg in DONE:
        continue
    ch = str(idx[pg].get('chapter') or '')
    if 'cover' in ch.lower() or 'vol' in ch.lower() or 'menu' in ch.lower():
        continue                       # 卷首/目录/封面等非故事页
    npn = pn_cnt.get(pg, 0)
    if npn < 3 or npn > 12:
        continue                       # 故事页的正常格数
    names = pn_named.get(pg, set())
    five_hit = len(names & FIVE)
    score = nlines.get(pg, 0) * 1.0 + npn * 3 + heads.get(pg, 0) * 1.5 + five_hit * 4
    cand.append((score, pg, len(names), npn, heads.get(pg, 0), nlines.get(pg, 0),
                 five_hit, sorted(names)[:5]))
cand.sort(reverse=True)
print('候选（难度 = 台词×1 + 格×3 + 头×1.5 + 五人×4）top20：')
print('  %-7s %-6s %-5s %-5s %-5s %-5s %s'
      % ('页', '分', '具名', '格', '头', '台词行', '具名角色'))
for s, pg, n, p, h, ln, f, nm in cand[:20]:
    print('  p%-6d %-6.1f %-5d %-5d %-5d %-5d ｜ %s'
          % (pg, s, n, p, h, ln, ','.join(nm)))

# 跨卷挑：每卷取分最高的 1-2 页，凑 5 页
byvol = defaultdict(list)
for item in cand:
    pg = item[1]
    byvol[idx[pg]['vol']].append(item)
pick = []
for vol in sorted(byvol):
    byvol[vol].sort(reverse=True)
    pick.append(byvol[vol][0])
    if len(pick) < 5 and len(byvol[vol]) > 1:
        pick.append(byvol[vol][1])
pick = pick[:5]
print('\n=== 选中的 5 页（跨卷、各卷最难）===')
for s, pg, n, p, h, ln, f, nm in pick:
    e = idx[pg]
    print('  p%-5d vol%d ch%-3s %-12s 具名%d 格%d 头%d 五人%d'
          % (pg, e['vol'], e.get('chapter_index'), e['chapter'], n, p, h, f))
json.dump([p[1] for p in pick], io.open('data/tmp/pages5b.json', 'w', encoding='utf-8'))
print('-> data/tmp/pages5b.json')
