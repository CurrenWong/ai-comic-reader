# -*- coding: utf-8 -*-
"""生成 chars/头图聚类/清单.md：所有未确认簇拼图的索引（按张数排序）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
st = json.load(io.open('data/clusters/cluster_stats.json', encoding='utf-8'))
CONFIRMED = {1294, 1346, 1153, 1108}   # 已确认：1294=清凝、1346=老君、1153=玄离
unk = [c for c in unk if c['cluster'] not in CONFIRMED]
unk.sort(key=lambda c: -c['n'])

have = set(os.listdir('chars/头图聚类'))
L = []
L.append('# 未确认簇拼图清单\n')
L.append('按张数降序。拼图在 `chars/头图聚类/`；每页最多 72 张，'
         '超过会分页并在标题标注「第 i/N 页，共 M 张」。\n')
L.append('已确认的（簇 1294 = 清凝）不在此列。\n')
L.append('\n| # | 簇 | 张数 | 跨页 | 起页 | 拼图 |')
L.append('|---|---|---|---|---|---|')
for i, c in enumerate(unk):
    base = '簇%04d_%d张' % (c['cluster'], c['n'])
    names = sorted(n for n in have if n.startswith(base))
    label = '、'.join('`%s`' % n for n in names) if names else '（未生成）'
    L.append('| %d | %d | **%d** | %d | p%d | %s |'
             % (i + 1, c['cluster'], c['n'], len(c['pages']), c['pages'][0], label))
L.append('\n## 规模 ≥11 张的（建议优先核对）\n')
big = [c for c in unk if c['n'] >= 11]
listed_heads = sum(c['n'] for c in unk)
L.append('**未确认的**中规模 ≥11 张的共 %d 个，覆盖 %d 张头图'
         '（另有已确认的簇 1294 = 清凝 75 张，不在本清单）。\n'
         % (len(big), sum(c['n'] for c in big)))
L.append('\n未确认簇总数为 %d（全库 %d 个，%d 个已被四人锚点覆盖）。'
         '**本清单只列规模 ≥10 张的 %d 个**，覆盖 %d 张头图；'
         '其余 %d 个未确认簇规模 <10 张（头图 %d 张），投入产出比低，需要时再出图。\n'
         % (st['unknown_clusters'], st['n_clusters'], st['known_clusters'],
            len(unk), listed_heads,
            st['unknown_clusters'] - len(unk), st['heads_in_unknown'] - listed_heads))
io.open('chars/头图聚类/清单.md', 'w', encoding='utf-8').write('\n'.join(L))
print('-> chars/头图聚类/清单.md（未确认 %d 个，其中 ≥11 张 %d 个，覆盖 %d 张）'
      % (len(unk), len(big), sum(c['n'] for c in big)))
