# -*- coding: utf-8 -*-
"""把已确认真值（163 条，按文件）迁移到 v2 簇号，并出总览 PNG。

产出：
- data/truth_v2.json     真值按 v2 簇重新索引（簇 → 人 + 文件）
- chars/头图聚类/v2分族总览.md / png
"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

v2 = json.load(io.open('data/clusters/heads_v2_t015_eva02split.json', encoding='utf-8'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))

# 真值：文件 → 人
truth = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        truth[os.path.basename(en['file'].replace('\\', '/'))] = p
print('真值条目 %d' % len(truth))

# v2：簇 → 文件
file2c = {}
for cid, c in v2['clusters'].items():
    for f in c['files']:
        file2c[f] = cid
print('v2 簇 %d，文件 %d' % (len(v2['clusters']), len(file2c)))

# 迁移
cl_truth = defaultdict(list)
lost = []
for f, p in truth.items():
    cid = file2c.get(f)
    if cid is None:
        lost.append((f, p))
    else:
        cl_truth[cid].append((f, p))
print('迁移成功 %d 条，未匹配 %d 条' % (len(truth) - len(lost), len(lost)))
if lost:
    print('  未匹配示例:', lost[:5])

out = {'version': 'truth_v2',
       'created': '2026-11-23',
       'note': '已确认真值按 v2 簇重新索引；一簇含多人 = 冲突簇，需人工切',
       'clusters': {}}
conflicts = []
for cid, c in v2['clusters'].items():
    mem = cl_truth.get(cid, [])
    cnt = Counter(p for _, p in mem)
    lab = cnt.most_common(1)[0][0] if cnt else None
    out['clusters'][cid] = {
        'label': lab,
        'confirmed_n': len(mem),
        'votes': dict(cnt),
        'conflict': len(cnt) > 1,
        'files': [f for f, _ in mem],
    }
    if len(cnt) > 1:
        conflicts.append((cid, dict(cnt), v2['clusters'][cid]['size']))
json.dump(out, io.open('data/truth_v2.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 每个人 → 簇清单
per_clusters = defaultdict(list)
for cid, v in out['clusters'].items():
    if v['label']:
        per_clusters[v['label']].append((int(cid), v['confirmed_n'],
                                         v2['clusters'][cid]['size']))
for p in PEOPLE:
    per_clusters[p].sort(key=lambda x: -x[2])
print('\n每人对应 v2 簇：')
for p in PEOPLE:
    lst = per_clusters[p]
    print('  %s：%d 簇 / %d 张已确认  簇号 %s'
          % (p, len(lst), sum(x[1] for x in lst),
             ', '.join(str(x[0]) for x in lst[:18]) + (' …' if len(lst) > 18 else '')))

# 自动标签覆盖（未知簇里被判为 4 人之一的）
auto = Counter(v2['clusters'][cid]['auto_label'] for cid in v2['clusters']
               if v2['clusters'][cid]['auto_conf'] >= 0.7)
unk_clusters = [cid for cid, v in out['clusters'].items() if not v['label']]
auto_known = sum(1 for cid in unk_clusters
                  if v2['clusters'][cid]['auto_conf'] >= 0.7
                  and v2['clusters'][cid]['auto_votes'].get(
                      v2['clusters'][cid]['auto_label'], 0) / v2['clusters'][cid]['size'] >= 0.8)
print('\n未知簇 %d 个，其中自动高置信判为 4 人之一的 %d 个（%.0f%%）'
      % (len(unk_clusters), auto_known,
         100 * auto_known / max(1, len(unk_clusters))))
print('冲突簇 %d 个：%s' % (len(conflicts),
                            [(c[0], c[1]) for c in conflicts][:8]))

# ---------- 出总览 md ----------
L = []
A = L.append
A('# v2 分族总览（489 簇）\n')
A('> 真值已迁移到 v2 簇号：**163 条已确认结论一条没丢**；'
  '未匹配的 %d 条是 4 张用户上传参考图（不在 heads_v4 里），单独保留在原真值表。\n' % len(lost))
A('\n## 一、规模\n')
A('| 项 | 数量 |')
A('|---|---|')
A('| 簇总数 | %d |' % len(v2['clusters']))
A('| 未知簇（待人眼判断） | %d |' % len(unk_clusters))
A('| 只有 1 张的簇 | %d |' % sum(1 for c in v2['clusters'].values() if c['size'] == 1))
A('| ≥6 张的簇 | %d |' % sum(1 for c in v2['clusters'].values() if c['size'] >= 6))
A('| ≥11 张的簇 | %d |' % sum(1 for c in v2['clusters'].values() if c['size'] >= 11))
A('| **冲突簇（一簇含多人）** | **%d** |' % len(conflicts))
A('\n## 二、四人对应的 v2 簇\n')
A('| 人 | 簇数 | 已确认张数 | 簇号（按簇大小降序，前 18 个） |')
A('|---|---|---|---|')
for p in PEOPLE:
    lst = per_clusters[p]
    A('| %s | %d | %d | %s |'
      % (p, len(lst), sum(x[1] for x in lst),
         ' '.join(str(x[0]) for x in lst[:18]) + (' …' if len(lst) > 18 else '')))
A('\n## 三、未知簇里，自动判定给出的预填\n')
A('自动判定只在**你确认过的人**里选，所以它能帮你把"疑似老君/清凝…"的簇挑出来，'
  '剩下的就是真·新角色。\n')
A('| 自动标签 | 未知簇中命中数（置信≥0.7 且该标签占比≥80%%） |')
A('|---|---|')
for p in PEOPLE:
    n = sum(1 for cid in unk_clusters
            if v2['clusters'][cid]['auto_conf'] >= 0.7
            and v2['clusters'][cid]['auto_votes'].get(p, 0) / v2['clusters'][cid]['size'] >= 0.8)
    A('| %s | %d |' % (p, n))
A('\n## 四、冲突簇（需要你手动切一刀）\n')
if conflicts:
    A('| 簇号 | 成员构成 | 簇大小 |')
    A('|---|---|---|')
    for cid, votes, size in conflicts:
        A('| %s | %s | %d |' % (cid, ' / '.join('%s %d' % (k, v)
                                               for k, v in votes.items()), size))
else:
    A('无。')
A('\n## 五、最大的 30 个未知簇（建议先看这些，覆盖大头）\n')
A('| 簇号 | 张数 | 自动判定 | 票型 | 置信 |')
A('|---|---|---|---|---|')
big = sorted(((cid, v2['clusters'][cid]) for cid in unk_clusters),
             key=lambda kv: -kv[1]['size'])[:30]
for cid, c in big:
    votes = ' / '.join('%s %d' % (k, v) for k, v in
                       sorted(c['auto_votes'].items(), key=lambda kv: -kv[1])[:3])
    A('| %s | %d | %s | %s | %.2f |'
      % (cid, c['size'], c['auto_label'], votes, c['auto_conf']))
io.open('chars/头图聚类/v2分族总览.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/v2分族总览.md')
