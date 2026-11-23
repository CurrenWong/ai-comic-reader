# -*- coding: utf-8 -*-
"""生成 chars/头图SigLIP聚类.md（含每人页码清单）。"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
H4 = 'chars/temp/heads_v4/'

rows = []
import csv
for r in csv.DictReader(io.open('data/clusters/head_siglip_assign.csv',
                                encoding='utf-8-sig')):
    r['sim'] = float(r['sim'])
    r['page'] = int(r['page'])
    rows.append(r)
cl = json.load(io.open('data/clusters/head_clusters.json', encoding='utf-8'))
summ = json.load(io.open('data/clusters/assign_summary.json', encoding='utf-8'))

TIERS = ['A 高置信', 'B 单模型高', 'C 存疑', 'D 不像四人']
cnt = Counter((r['siglip'], r['tier']) for r in rows)


def pages(files):
    ps = sorted({int(os.path.basename(f)[:4]) for f in files})
    return ps


L = []
L.append('# 头图 SigLIP 聚类（3414 张 heads_v4）\n')
L.append('脚本 `tools/util/cluster_heads.py`；逐张结果 '
         '`data/clusters/head_siglip_assign.csv`；人工核对拼图在 `chars/头图聚类/`。\n')

L.append('## 一、有种子分配（用唯一真值表当种子）\n')
L.append('44 张 heads_v4 锚点算四人类中心 → 3414 张头图各归最近类中心。\n')
L.append('分层阈值由锚点自身的同人平均相似度标定：高置信 **%.3f**、低置信 **%.3f**'
         '（清凝 0.873 / 老君 0.856 / 无限 0.841 / 玄离 0.848 中位）。\n'
         % (summ['T_HIGH'], summ['T_LOW']))
L.append('\n| 人 | A 高置信 | B 单模型高 | C 存疑 | D 不像四人 | 合计 |')
L.append('|---|---|---|---|---|---|')
for p in PEOPLE:
    vs = [cnt[(p, t)] for t in TIERS]
    L.append('| %s | %d | %d | %d | %d | %d |' % (p, *vs, sum(vs)))
L.append('| **合计** | %d | %d | %d | %d | 3414 |'
         % tuple(sum(cnt[(p, t)] for p in PEOPLE) for t in TIERS))
L.append('\n- A = SigLIP 相似度 ≥ 阈值 **且** CLIP 类中心判为同一人（双模型一致）。')
L.append('- B = 只有 SigLIP 高、CLIP 意见不同 → 老君↔无限 多是这一档。')
L.append('- D = 连 0.828 都不到 → 基本不是这四人（推测是配角/路人/非常规构图）。\n')

L.append('## 二、无监督聚类（不看种子）\n')
L.append('3414 张 + 44 锚点做余弦平均连接层次聚类。阈值扫描：\n')
L.append('\n| 余弦距离 | 相似度 | 簇数 | 含锚点簇 | 最大簇 | 跨人簇 |')
L.append('|---|---|---|---|---|---|')
for d, s, n, has, mx, mix in [(0.08, 0.92, 2167, 38, 33, 0), (0.10, 0.90, 1458, 33, 86, 0),
                              (0.12, 0.88, 954, 24, 165, 3), (0.14, 0.86, 583, 17, 239, 4),
                              (0.16, 0.84, 346, 13, 675, 2), (0.18, 0.82, 217, 9, 1062, 2),
                              (0.20, 0.80, 136, 5, 1797, 1), (0.25, 0.75, 47, 1, 3180, 1)]:
    L.append('| %.2f | %.2f | %d | %d | %d | %d |' % (d, s, n, has, mx, mix))
L.append('\n**采用 0.90**：%d 簇、**没有任何一簇同时含两个人的锚点**（干净），最大簇 %d 张。'
         % (cl['n_clusters'], max(c['n'] for c in cl['clusters'])))
L.append('再松一档（0.88）就出现 3 个跨人簇 —— 说明 0.90 正好卡在"同人相连、异人分开"的边界上。\n')

L.append('\n### 每人的纯簇候选池（含其人锚点的所有簇的并集）\n')
L.append('\n| 人 | 含锚点簇 | 候选池 | Part A 判断一致 | 一致率 |')
L.append('|---|---|---|---|---|')
for p in PEOPLE:
    s = cl['pools'][p]
    L.append('| %s | %d | %d 张 | %d 张 | **%.0f%%** |'
             % (p, s['clusters'], s['pool'], s['agree'], s['agree_rate'] * 100))
L.append('\n- 清凝 98%、玄离 94% → **池子可信**，可以直接当候选集用。')
L.append('- 老君 78% → 池里混进约两成被判成无限/其他的头。')
L.append('- **无限只有 54%**：它的池被老君污染最重（老君↔无限 的老问题，'
         '聚类只能把两人各自的簇分开，但簇内仍可能混入对方的非锚点样本）。')
L.append('- 四人的含锚点簇合计只有 %d 个（总 %d 簇）→ **这四人只占全库一小部分**，'
         '其余 %d 个无锚点簇是配角/路人/非常规构图。\n'
         % (sum(cl['pools'][p]['clusters'] for p in PEOPLE), cl['n_clusters'],
            sum(1 for c in cl['clusters'] if not c['anchor'])))

L.append('## 三、潜在未登记角色（成员多且无锚点的簇）\n')
L.append('\n| 排名 | 簇 | 张数 | 例 |')
L.append('|---|---|---|---|')
unk = sorted((c for c in cl['clusters'] if not c['anchor']), key=lambda c: -c['n'])
for k, c in enumerate(unk[:10]):
    L.append('| %d | %d | %d | %s |' % (k + 1, c['cluster'], c['n'], '—'))
L.append('\n前 3 个已出拼图（`chars/头图聚类/未知角色_01..08_*.jpg`）。'
         '75 张那个很可能是个有名字的主要配角 —— 需要你看图确认。\n')

L.append('## 四、可直接用的每人页码清单\n')
L.append('\n口径：**A 层**（SigLIP+CLIP 双模型一致）= 可直接采信；'
         '**纯簇池** = 无监督聚类给出、含该人锚点的簇成员（清凝/玄离 可信，'
         '无限需人眼复核）。\n')
for p in PEOPLE:
    arows = [r for r in rows if r['siglip'] == p and r['tier'] == 'A 高置信']
    pg = sorted({r['page'] for r in arows})
    L.append('\n**%s**：A 层 %d 张，覆盖 %d 页；纯簇池 %d 张（%d 簇）\n'
             % (p, len(arows), len(pg), cl['pools'][p]['pool'],
                cl['pools'][p]['clusters']))
    L.append('`%s`\n' % ' '.join('p%d' % x for x in pg[:70]))
    if len(pg) > 70:
        L.append('…另 %d 页（完整清单见 `data/clusters/head_siglip_assign.csv`）\n'
                 % (len(pg) - 70))

L.append('\n## 五、注意事项\n')
L.append('1. 这是**候选**不是真值：Part A 在锚点上的留一准确率是类中心 89.6%，'
         '落到全库会更低（异人样本、非典型姿态都会拉低）。')
L.append('2. **老君↔无限 不可自动裁决**：描述层逐字相同，只能人眼看白额带/银饰。')
L.append('3. heads_v4 是全库检出的人头，含大量配角；D 层 %d 张基本不是这四人。'
         % sum(cnt[(p, 'D 不像四人')] for p in PEOPLE))
L.append('4. 想扩真值表：优先确认各人 `_纯簇池.jpg` 拼图，再按 D 层之外的 A/B 层批量纳入。\n')

io.open('chars/头图SigLIP聚类.md', 'w', encoding='utf-8').write('\n'.join(L))
print('-> chars/头图SigLIP聚类.md（%d 行）' % len('\n'.join(L).splitlines()))
