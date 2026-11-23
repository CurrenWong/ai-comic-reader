# -*- coding: utf-8 -*-
"""记录：当前聚类方法 + 为什么不能用 HDBSCAN（附实测证据）。"""
import io

F = r'D:\Project\AI_comic_reader\docs\FINDINGS.md'
s = io.open(F, encoding='utf-8').read()
add = """
---

## 当前聚类方法 + 为什么不用 HDBSCAN（2026-11-23 实测）

### 现在用的是：凝聚型层次聚类 + 固定阈值切树（不是 HDBSCAN）

`tools/util/cluster_heads.py`：

```python
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.cluster.pdist import pdist          # 实际为 scipy.spatial.distance.pdist
Zl = linkage(pdist(Z, metric='cosine'), method='average')   # 平均连接
lab = fcluster(Zl, t=0.10, criterion='distance')            # 余弦距离 0.10 = 相似度 0.90
```

- 输入：`chars/temp/heads_v4/` 全部 3414 张的 **SigLIP-B/16-224**（768 维、L2 归一化）
  ＋ 最初 44 个锚点拼在末尾（保证簇号稳定）。
- 参数：**余弦距离** + **average linkage**（平均连接，比 single 抗链式合并）
  + 固定阈值 0.10。scipy 1.18.0。
- 阈值来源：扫过 0.08–0.25。**0.10（相似度 0.90）** 是"同人相连、异人分开"的临界点 ——
  再松一档到 0.12（0.88）就出现 3 个同时含两个人的簇。
- 另外 `verify_models.py` / A 步分配用的是**类中心最近邻**（余弦 argmax），不是聚类。

### 为什么不能用 HDBSCAN（密度型）

1. 环境里**没装** `sklearn` / `hdbscan`（`scipy` 有）。但这只是次要原因。
2. **根本原因：本库没有"密度谷"，密度型聚类只会吐出一个巨簇。** 实测：

| 检验 | 结果 |
|---|---|
| 到第 10 近邻的余弦距离 | p5 0.065 / **p50 0.095** / p95 0.157 / max 0.287，**单峰、无谷**（IQR/p50 = 0.38） |
| 互 10-NN 图连通分量 | 495 个，但**最大一个就含 2782 点（81.5%）** |
| 该巨分量的成分 | **四个人全在里面**：清凝 82、老君 39、玄离 20、无限 10（平均内部相似度 0.786） |

即：81.5% 的头图（含全部四个人）在互 kNN 图里连成一片 —— HDBSCAN 的判断会是
"这是一坨，挤出去 17% 的噪声点（495 个小分量）"，**得不到"人"这个层级的簇**。

**结论**：在这套"同风格小头像、相似度饱和"的数据上，密度型聚类（HDBSCAN/DBSCAN）
不如固定阈值切层次树 —— 后者至少能通过调阈值控制粒度，而且簇号稳定、可复现。
"""
if '当前聚类方法 + 为什么不用 HDBSCAN' not in s:
    io.open(F, 'w', encoding='utf-8').write(s.rstrip() + '\n' + add)
    print('FINDINGS.md 已记录')
else:
    print('已存在')
