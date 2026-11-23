# -*- coding: utf-8 -*-
"""对照：用户人工确认版（user_names.json，Q 簇） vs 当前真值表（names_k，K 簇）。

Q 簇的文件在 chars/heads/，当前簇表在 chars/temp/heads_v4/，用文件名主体对齐。
"""
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

un = json.load(open('data/user_names.json', encoding='utf-8'))
names_k = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
graph = json.load(open('data/person_graph3.json', encoding='utf-8'))
persons = {p['id']: p for p in graph['persons']}

base = lambda f: os.path.basename(f)
# Q 簇用 chars/heads/p0146_5_2.jpg，当前簇用 chars/temp/heads_v4/0146_5_2.jpg，去掉 p 前缀对齐
norm = lambda f: base(f).lstrip('p')

# 文件（主体名） → 当前 K 簇
f2k = {}
for cid, c in clusters.items():
    for f in c['files']:
        f2k.setdefault(norm(f), cid)

# 人物 → 名下 K 簇
owner = {}
for p, v in names_k.items():
    for cid in v.get('clusters', []):
        owner.setdefault(cid, p)

# 人物 → 名下文件（主体名）
pf_base = {p: {norm(f) for f in fs} for p, fs in pf.items()}

L = []
L.append('# 人工确认版 ↔ 当前真值表 对照')
L.append('')
L.append('> 人工确认版：`data/user_names.json`（Q 簇级，含你的指认与备注）')
L.append('> 当前真值表：`data/names_k.json` + `data/names_k_files.json`（K 簇级）')
L.append('')

summary = []
for p, v in un.items():
    qids = v.get('pids') or []
    extra = v.get('extra_members') or []
    keep = moved = lost = 0
    detail = []
    for q in qids:
        mem = persons.get(q, {}).get('members', [])
        ks = Counter()
        for f in mem:
            k = f2k.get(norm(f))
            if k is None:
                continue
            ks[k] += 1
        if not ks:
            detail.append((q, len(mem), '成员已不在当前簇表', {}))
            lost += len(mem)
            continue
        ok = sum(c for k, c in ks.items() if owner.get(k) == p)
        other = sum(c for k, c in ks.items() if k in owner and owner[k] != p)
        none = sum(c for k, c in ks.items() if k not in owner)
        keep += ok
        moved += other
        lost += none
        detail.append((q, len(mem), '同人%d 串人%d 未命名%d' % (ok, other, none),
                       dict(ks.most_common(3))))
    ex_keep = sum(1 for f in extra if norm(f) in pf_base.get(p, set()))
    summary.append((p, qids, extra, keep, moved, lost, ex_keep))
    L.append('## %s' % p)
    L.append('')
    L.append('- 备注：%s' % v.get('note', ''))
    L.append('- 确认簇：%s' % ('、'.join(qids) if qids else '（无）'))
    if extra:
        L.append('- 人工补入成员 %d 个 → 真值表仍在名下 %d 个' % (len(extra), ex_keep))
    L.append('- 确认成员在真值表中的落点：**同人 %d / 串到别人 %d / 未命名 %d**'
             % (keep, moved, lost))
    L.append('')
    L.append('| 确认簇 | 成员数 | 落点 | 主要 K 簇 |')
    L.append('|---|---|---|---|')
    for q, n, txt, ks in detail:
        L.append('| %s | %d | %s | %s |'
                 % (q, n, txt, '、'.join('%s(%d)' % (k, c) for k, c in ks.items())))
    L.append('')

L.insert(4, '## 总览')
L.insert(5, '')
L.insert(6, '| 人物 | 确认簇 | 确认成员 同人/串人/未命名 | 补入成员保留 |')
L.insert(7, '|---|---|---|---|')
for p, qids, extra, keep, moved, lost, ex_keep in summary:
    L.insert(8 + summary.index((p, qids, extra, keep, moved, lost, ex_keep)),
             '| %s | %s | %d / %d / %d | %d/%d |'
             % (p, '、'.join(qids) if qids else '—', keep, moved, lost,
                ex_keep, len(extra)))
L.insert(9, '')

os.makedirs('chars', exist_ok=True)
open('chars/确认版对照.md', 'w', encoding='utf-8').write('\n'.join(L))

print('人物  确认簇  同人/串人/未命名  补入保留')
for p, qids, extra, keep, moved, lost, ex_keep in summary:
    print('%-5s %-12s %3d /%3d /%3d   %d/%d'
          % (p, '、'.join(qids) if qids else '—', keep, moved, lost,
             ex_keep, len(extra)))
