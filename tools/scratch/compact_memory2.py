# -*- coding: utf-8 -*-
"""把 MEMORY.md 压到 200 行以内（并掉两处冗余）。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()
reps = [
    ('- **聚类方法**：`tools/util/cluster_heads.py` = scipy **层次聚类 + 固定阈值切树**\n'
     '  （`linkage(pdist(Z,\'cosine\'),\'average\')` + `fcluster(t=0.10)`，即相似度 0.90）。\n'
     '  **不是 HDBSCAN**（实测只会切 2–5 簇、四人挤一块，F1 0.559 < 层次 0.751；\n'
     '  sklearn BallTree 不支持 cosine，须 `metric=\'precomputed\'`）。阈值 0.10 是**故意**的：\n'
     '  零跨人簇（纯度 1.000），人眼逐簇标注需要；同人切成多个纯簇无所谓。',
     '- **聚类方法**：`tools/util/cluster_heads.py` = scipy 层次聚类 + 固定阈值切树\n'
     '  （`linkage(pdist(Z,\'cosine\'),\'average\')` + `fcluster(t=0.10)`，相似度 0.90）。\n'
     '  **不是 HDBSCAN**（实测只切 2–5 簇、四人挤一块；BallTree 不支持 cosine，须\n'
     '  `metric=\'precomputed\'`）。阈值 0.10 是故意的：零跨人簇（纯度 1.000），人眼逐簇\n'
     '  标注需要；同人切成多个纯簇无所谓（1294/1346/1108 分别登记即可）。'),
    ('- 进度：1458 簇 / 3414 张；已确认角色 37 簇（572 张 = 16.8%），未确认 1421 簇（83.2%）；\n'
     '  未确认且 ≥11 张的 19 个已全部发用户，等他逐个报归属。',
     '- 进度：1458 簇 / 3414 张；已确认角色 37 簇（572 张 = 16.8%），未确认 1421 簇（83.2%）；\n'
     '  未确认且 ≥11 张的 19 个已全部发用户核对。'),
]
for a, b in reps:
    if a in s:
        s = s.replace(a, b)
io.open(P, 'w', encoding='utf-8').write(s)
s2 = io.open(P, encoding='utf-8').read()
print('行数 %d / 200，%.1f KB / 20 KB' % (len(s2.splitlines()),
                                        len(s2.encode('utf-8')) / 1024))
