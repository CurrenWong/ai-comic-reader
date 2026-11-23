# -*- coding: utf-8 -*-
"""生成 chars/头图分族统计.md。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
st = json.load(io.open('data/clusters/cluster_stats.json', encoding='utf-8'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))

L = []
L.append('# 头图分族统计\n')
L.append('口径：聚类用**原来的 44 个锚点**重算（输入不变 → 簇号与你正在看的完全一致），'
         '标签改用**扩充后的真值表**（%d 条）统计每簇含多少已确认样本。'
         '阈值 = SigLIP 余弦相似度 0.90（距离 0.10）。\n' % final['total'])

L.append('## 一、总览\n')
L.append('\n| | 数量 | 占比 |')
L.append('|---|---|---|')
L.append('| 簇总数 | **%d** | 100%% |' % st['n_clusters'])
L.append('| 头图总数 | %d | — |' % st['n_heads'])
L.append('| **已被四人锚点覆盖的簇** | **%d** | %.1f%% 的簇 |'
         % (st['known_clusters'], st['known_clusters'] / st['n_clusters'] * 100))
L.append('| 其中的头图 | %d | %.1f%% 的头图 |'
         % (st['heads_in_known'], st['heads_in_known'] / st['n_heads'] * 100))
L.append('| **未确认的簇**（无任何四人锚点） | **%d** | %.1f%% 的簇 |'
         % (st['unknown_clusters'], st['unknown_clusters'] / st['n_clusters'] * 100))
L.append('| 其中的头图 | %d | %.1f%% 的头图 |'
         % (st['heads_in_unknown'], st['heads_in_unknown'] / st['n_heads'] * 100))
L.append('\n**一句话**：四人（清凝/老君/无限/玄离）只在 %d 个簇里出现过，'
         '覆盖 %d 张头图（%.1f%%）；剩下 %d 个簇、%d 张头图（%.1f%%）'
         '目前没有任何已确认标注 —— 这些是配角/路人/其他角色。\n'
         % (st['known_clusters'], st['heads_in_known'],
            st['heads_in_known'] / st['n_heads'] * 100, st['unknown_clusters'],
            st['heads_in_unknown'], st['heads_in_unknown'] / st['n_heads'] * 100))

L.append('## 二、已确认角色的分族\n')
L.append('\n| 角色 | 真值表样本 | 落在几个簇 | 这些簇的头图数 | 占全库 |')
L.append('|---|---|---|---|---|')
for p in PEOPLE:
    d = st['per_person'][p]
    L.append('| %s | %d 张 | **%d 个簇** | %d 张 | %.1f%% |'
             % (p, final['person'][p]['n'], d['clusters'], d['heads'],
                d['heads'] / st['n_heads'] * 100))
L.append('\n- 清凝的 %d 张样本落在 %d 个簇 —— 主要是簇 1294（75 张），'
         '另有零星几张落在别的簇（说明其头像存在不止一种画法/角度）。'
         % (final['person']['清凝']['n'], st['per_person']['清凝']['clusters']))
L.append('- 老君/玄离各 8 簇、无限 10 簇，都远小于清凝的样本量，'
         '但簇数接近 → 每人都有 2–4 种明显不同的画法变体。')

L.append('\n## 三、簇的规模分布\n')
L.append('\n| 簇规模 | 簇数 | 占簇数 | 头图数 | 占头图 |')
L.append('|---|---|---|---|---|')
for d in st['distribution']:
    L.append('| %s | %d | %.1f%% | %d | %.1f%% |'
             % (d['name'], d['clusters'], d['clusters'] / st['n_clusters'] * 100,
                d['heads'], d['heads'] / st['n_heads'] * 100))
L.append('\n**读法**：')
L.append('- **61.7%% 的簇只有 1 张**（899 个），占了 26.3%% 的头图 —— 头图库极度碎片化，'
         '说明大量样本是"只出现过一次的独特姿态/视角"，或者本身就是画风差异很大的路人。')
L.append('- 规模 ≥11 张的簇只有 %d 个，却装了 %d 张头图（%.1f%%）—— '
         '**大头在少数几个簇里**，这也是为什么先核对大簇性价比最高。'
         % (sum(d['clusters'] for d in st['distribution'] if d['name'] in
                ('11–30 张', '31–100 张', '100 张以上')),
            sum(d['heads'] for d in st['distribution'] if d['name'] in
                ('11–30 张', '31–100 张', '100 张以上')),
            sum(d['heads'] for d in st['distribution'] if d['name'] in
                ('11–30 张', '31–100 张', '100 张以上')) / st['n_heads'] * 100))
L.append('- 没有 100 张以上的簇 → 全库没有"一个角色占绝对多数"的情况。')

L.append('\n## 四、最大的未确认簇（按张数，前 25）\n')
L.append('\n| # | 簇 | 张数 | 跨页数 | 起页 |')
L.append('|---|---|---|---|---|')
for i, c in enumerate(st['top_unknown'][:25]):
    L.append('| %d | %d | %d | %d | p%d |'
             % (i + 1, c['cluster'], c['n'], len(c['pages']), c['pages'][0]))
L.append('\n拼图在 `chars/头图聚类/簇%04d_%d张*.jpg`（已修好分页，标题会写「第 i/N 页，共 M 张」）。\n'
         % (st['top_unknown'][0]['cluster'], st['top_unknown'][0]['n']))

L.append('## 五、结论与建议\n')
L.append('1. 四人一共只占 **%d 个簇 / %.1f%% 的头图**，说明这部漫画的人物远比四人多；'
         '要完整标注，工作量的大头在这 %d 个未确认簇上。'
         % (st['known_clusters'], st['heads_in_known'] / st['n_heads'] * 100,
            st['unknown_clusters']))
L.append('2. **优先核对规模 ≥11 张的 %d 个簇**（覆盖 %d 张 = %.1f%% 的头图）；'
         '规模 1–5 张的 %d 个簇先放着，投入产出比太低。'
         % (sum(d['clusters'] for d in st['distribution'] if d['name'] in
                ('11–30 张', '31–100 张')),
            sum(d['heads'] for d in st['distribution'] if d['name'] in
                ('11–30 张', '31–100 张')),
            sum(d['heads'] for d in st['distribution'] if d['name'] in
                ('11–30 张', '31–100 张')) / st['n_heads'] * 100,
            sum(d['clusters'] for d in st['distribution'] if d['name'] in
                ('1 张', '2 张', '3–5 张'))))
L.append('3. 每确认一个簇，就用扩充后的真值表重跑一次聚类 —— 类中心越准，'
         '剩下的簇越干净。')
L.append('\n图：`chars/头图分族统计.png`\n')

io.open('chars/头图分族统计.md', 'w', encoding='utf-8').write('\n'.join(L))
print('-> chars/头图分族统计.md（%d 行）' % len('\n'.join(L).splitlines()))
