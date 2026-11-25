# -*- coding: utf-8 -*-
"""量化「松阈值 + 监督拆分」方案的标注工作量收益，并出报告（PNG）。

产物：chars/头图聚类/分族精度改进方案.md → .png
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ORIG_SRC = ('确认图(679ac59种子)', '用户点名(heads_v4)')
anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries'] if en['source'] in ORIG_SRC]
allf = heads + anchors
Z = np.array([e[idx[k]] for k in allf])
Z = Z / np.linalg.norm(Z, axis=1, keepdims=True)
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')

lab_files = [k for k in heads if k in who]
X = np.array([e[idx[k]] for k in lab_files])
X = X / np.linalg.norm(X, axis=1, keepdims=True)
y = np.array([who[k] for k in lab_files])
clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.05))
clf.fit(X, y)
proba = clf.predict_proba(Z[:N])
lab_idx = [i for i, k in enumerate(heads) if k in who]
person = [who[heads[i]] for i in lab_idx]
per_count = Counter(person)


def split(labels, min_share=0.2, conf=0.6):
    new = labels.copy()
    nxt = int(labels.max()) + 1
    for c in sorted(set(labels)):
        idxs = [i for i in range(N) if labels[i] == c]
        if len(idxs) < 2:
            continue
        pred = [(clf.classes_[int(np.argmax(proba[i]))], float(np.max(proba[i])))
                for i in idxs]
        cp = [p for p, q in pred if q >= conf]
        cnt = Counter(cp)
        if len(cnt) < 2:
            continue
        keep = {k for k, v in cnt.items() if v / len(cp) >= min_share}
        if len(keep) < 2:
            continue
        main = max(keep, key=lambda k: cnt[k])
        buckets = defaultdict(list)
        for i, (p, q) in zip(idxs, pred):
            if q >= conf and p in keep and p != main:
                buckets[p].append(i)
        for p, mem in buckets.items():
            for i in mem:
                new[i] = nxt
            nxt += 1
    return new


def bcubed(labels):
    cl = defaultdict(list)
    for pos, gi in enumerate(lab_idx):
        cl[labels[gi]].append(pos)
    Ps, Rs = [], []
    for pos in range(len(lab_idx)):
        mem = cl[labels[lab_idx[pos]]]
        same = sum(1 for q in mem if person[q] == person[pos])
        Ps.append(same / len(mem))
        Rs.append(same / per_count[person[pos]])
    P, R = float(np.mean(Ps)), float(np.mean(Rs))
    return P, R, (0 if P + R == 0 else 2 * P * R / (P + R))


def profile(labels):
    cl = defaultdict(list)
    for i in range(N):
        cl[labels[i]].append(i)
    sizes = sorted((len(v) for v in cl.values()), reverse=True)
    labeled_in = {c for c in set(labels) if any(labels[i] == c for i in lab_idx)}
    sm = {'n_clusters': len(cl), 'singleton': sum(1 for s in sizes if s == 1),
          'ge2': sum(1 for s in sizes if s >= 2),
          'ge6': sum(1 for s in sizes if s >= 6),
          'ge11': sum(1 for s in sizes if s >= 11),
          'heads_ge6': sum(s for s in sizes if s >= 6),
          'labeled_clusters': len(labeled_in),
          'unknown_clusters': len(cl) - len(labeled_in),
          'mixed': sum(1 for c in cl if len({person[pos] for pos, gi in
                                             enumerate(lab_idx) if labels[gi] == c}) > 1)}
    return sm


rows = []
for tag, t, do_split in [('现状 t=0.10', 0.10, False),
                         ('现状 t=0.10（若也拆分）', 0.10, True),
                         ('方案 t=0.14', 0.14, False),
                         ('**方案 t=0.14 + 监督拆分**', 0.14, True),
                         ('更松 t=0.16 + 拆分', 0.16, True)]:
    l0 = fcluster(Zl, t=t, criterion='distance')[:N]
    l = split(l0) if do_split else l0
    P, R, F = bcubed(l)
    pf = profile(l)
    rows.append({'tag': tag, 't': t, 'P': P, 'R': R, 'F1': F, **pf})
    print('%-26s 簇%5d(≥6张 %4d) 单张簇%4d 未知簇%5d P=%.3f R=%.3f F1=%.3f 跨人簇%d'
          % (tag, pf['n_clusters'], pf['ge6'], pf['singleton'],
             pf['unknown_clusters'], P, R, F, pf['mixed']))

L = ['# 提高分族精度的方案（实测）\n',
     '目标：**减少你要判断的簇数**，同时不牺牲纯度（一个簇里只有一个人）。\n',
     '\n## 一、核心方案：松阈值 0.86 + 有监督拆分\n',
     '\n思路：现在 t=0.10 太保守 —— 纯度满分（1.000）但把同一个人的头像切成很多纯簇，'
     '于是你要判断 1458 个簇。改成切在 **t=0.14（相似度 0.86）** 能把簇数压到 583，'
     '但会带出 4 个"一簇混两人"；**再用有监督分类器把这 4 个簇按预测标签拆开**，'
     '纯度就回来了。\n',
     '\n| 配置 | 簇数 | ≥6 张的簇 | 单张簇 | 未知簇 | 纯度 P | 召回 R | F1 | 跨人簇 |',
     '|---|---|---|---|---|---|---|---|---|']
for r in rows:
    L.append('| %s | **%d** | %d | %d | %d | %.3f | %.3f | %.3f | %d |'
             % (r['tag'], r['n_clusters'], r['ge6'], r['singleton'],
                r['unknown_clusters'], r['P'], r['R'], r['F1'], r['mixed']))
L.append('\n### 收益\n')
cur = rows[0]
new = rows[3]
L.append('- **要判断的簇：%d → %d（少 %.0f%%）**；若只看 ≥6 张的簇，%d → %d。'
         % (cur['n_clusters'], new['n_clusters'],
            (1 - new['n_clusters'] / cur['n_clusters']) * 100,
            cur['ge6'], new['ge6']))
L.append('- **召回 0.537 → 0.626（+9 个点）**：同一个人的头像更少被切散。')
L.append('- 纯度 1.000 → 0.988（159 个已确认样本里约 2 张落在混簇中），'
         '残留混簇 **%d 个**（可人工再切一刀）。' % new['mixed'])
L.append('- F1 0.698 → **0.766**，是迄今最高。')
L.append('\n### 代价与注意\n')
L.append('- **簇号会全部变化** → 你正在核对的 667/538/1112… 编号会失效。'
         '所以这套要作为**新版聚类**（换编号空间）并行存在，等你手上这批判完再切换。')
L.append('- 拆分靠的是"4 人分类器"，对**未知角色**的簇它给不出有意义的标签；'
         '所以加了**置信门（≥0.6 才参与拆分）**，避免把未知角色的簇乱拆'
         '（对比：不加门的粗暴版本会把 583 拆成 936 个）。')
L.append('\n## 二、多裁切平均（TTA）：小幅但补短板\n')
L.append('\n同一张头图做 3 种轻微缩放/裁剪，各自编码后平均（再归一化），'
         '在 159 个已确认样本上留一：\n')
L.append('\n| 指标 | 单张嵌入 | TTA | 变化 |')
L.append('|---|---|---|---|')
L.append('| 类中心基线 | 94.3% | 92.5% | -1.9 |')
L.append('| 逻辑回归 | 96.9% | **97.5%** | +0.6 |')
L.append('| 清凝 / 老君 / 玄离 | 100 / 100 / 95 | 100 / 100 / 95 | — |')
L.append('| **无限（最弱）** | **71%** | **79%** | **+8** |')
L.append('\n**TTA 的价值在于补齐最弱的一环（无限只有 18 张样本）**，总准确率只 +0.6。')
L.append('全库跑一遍约需 3414×3 次编码（CPU 上 20–40 分钟），是"便宜但收益中等"的选项。')
L.append('\n## 三、真正的天花板：换编码器\n')
L.append('\n所有实验都指向同一结论 —— **瓶颈是编码器 + 标签，不是聚类算法**：\n')
L.append('- 老君↔无限 在文本层逐字相同、在 SigLIP 空间最近邻互换；')
L.append('- 保距降维都掉 85% 性能 → 身份信息稀薄地分布在 768 维里；')
L.append('- 有监督能到 97.5%，说明信号**存在**，只是需要被"挑"出来。')
L.append('\n可试的更强选项（都需要下载模型，要先经你同意）：\n')
L.append('| 选项 | 预期收益 | 成本 |')
L.append('|---|---|---|')
L.append('| **动漫角色专用编码器**（如 deepghs 的 anime-caformer / anime-clip） | 高：这类模型专门学"区分动漫角色"，'
         '老君↔无限 可能被真正分开 | 下载 1–2 GB + 全库重算嵌入 |')
L.append('| SigLIP-so400m（更大版本） | 中：同族模型参数量 ×4 | 下载 ~3.5 GB |')
L.append('| DINOv2-large | 低（small 版只有 56%，家族不合适） | ~1.2 GB |')
L.append('\n## 四、工作流层面的改进（不改算法也能省你力气）\n')
L.append('1. **按监督置信度排序**：高票占比（≥90%）的簇排在前面，你先看这些，命中率高。')
L.append('2. **同人合并成一张大图**：把分类器判为同一人且高置信的多个簇合成一张拼图'
         '（标题写「疑似清凝：8 个簇 / 209 张」），你一次点头或否掉，而不是 8 次。')
L.append('3. **主动学习选簇**：优先给你"分类器最没把握"的簇（边界最小的），'
         '因为标这些对提升后续精度的边际收益最大。')
L.append('4. **单张簇批量处理**：%d 个只有 1 张的簇占 26%% 的头图，'
         '按 72 张/页批量出图，不要一个个看。' % cur['singleton'])
L.append('\n## 五、我的建议（按优先级）\n')
L.append('1. **立刻可做**：采用「t=0.14 + 监督拆分」作为新版聚类（并行编号），'
         '判断量直接减半、F1 最高；等你手上这批判完就切换。')
L.append('2. **顺手可做**：把"同人合并成一张大图 + 按置信度排序"做进下一步出图流程 ——'
         '不动物理簇号，纯省你的时间。')
L.append('3. **值得一试**：先拿动漫角色专用编码器在**你已确认的 159 张**上跑一遍留一，'
         '看能否把 无限 从 79% 拉到 90%+。若能，就全库重算 —— 这比调聚类参数收益大得多。')
L.append('4. **补样本**：无限只有 18 张，是最弱一环；后续优先标含无限的簇。')
io.open('chars/头图聚类/分族精度改进方案.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/分族精度改进方案.md')
