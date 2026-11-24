# -*- coding: utf-8 -*-
"""v4 定稿后更新记忆：热层指针 + 冷层第 8 节（含"我能看图"的重要更正）。"""
import io

HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'

s = io.open(HOT, encoding='utf-8').read()
old = """- **聚类用 SigLIP-B、判定用 SigLIP-B⊕EVA02**（动画专用 tagger；无限 71%→86%）。
  EVA02 **不能聚类**（余弦空间不区分人）。v2 分族 = t=0.15+拆分 → **489 簇/未知 472**
  （旧 1458/1421），**簇号与旧不兼容**，见 `data/clusters/heads_v2_t015_eva02split.json`。"""
new = """- **聚类用 SigLIP-B、判定用 SigLIP-B⊕EVA02**（动画专用 tagger；无限 71%→86%）。
  EVA02 **不能聚类**（余弦空间不区分人）。**现行分族 = v4：t=0.16+拆分 → 423 簇**
  （`data/clusters/heads_v4_t016_groupsplit.json` + `data/truth_v4.json`），
  旧 1458/489/408 簇的编号**全部作废**。核对图在 `chars/头图聚类/v4/`，
  **一个判定组一张图**（簇号_判定_张数.jpg）。
- ✅ **我能用 `view_image` 直接看图**（2026-11-23 实测有效）→ 可自查拼图、判断簇内是否多人。"""
assert old in s
s = s.replace(old, new)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 8. v4 分族（现行唯一版，2026-11-23）+ 两条重要更正

### 现行聚类
`data/clusters/heads_v4_t016_groupsplit.json`（423 簇）+ `data/truth_v4.json`（真值按 v4 索引）。
方法：层次聚类(cosine, average) **t=0.16（相似度 0.84）** + SigLIP-B⊕EVA02-r224 融合判定拆分
（**置信门 0.40，少数标签组 ≥2 张即拆出**，不再要求占比）。
规模：423 簇 / 未知 406 / 单张 143 / ≥6 张 83 / ≥11 张 50 /
**含 ≥2 种判定的簇 91 个（其中真有 2 种以上判定的只有 9 个）** / **与已确认标签冲突 0 个**。

### 更正 1：之前报的「纯度 P=0.988」是虚高
那个纯度**只在已确认的 159 张上算**（簇内只取已确认成员），等于默认簇里都是这四个人。
诚实口径（簇内含所有成员、未知角色不在真值表里）纯度只有 0.22。
**混不混人要用「判定标签分布」衡量**，不能靠已确认样本的 BCubed：
- 混簇(严)：簇内 ≥2 种标签，各占 ≥15% 且各 ≥2 张
- 混簇(宽)：簇内 ≥2 种标签，各占 ≥15%（含单张游离成员）
- 冲突簇：簇内含两个已确认的人 → v4 = 0

### 更正 2：**我能看图**（以前记的"本机模型无法看图"只对 heads_full.jsonl 那条 VLM 描述链成立）
`view_image` 直接可用 → 出图后可以自己复核（本次靠它发现簇 8 里混了 4 个角色：
玄离=紫眼尖耳、无限=额带琥珀眼、清凝=绿发带）。
拼图里已确认的头图有绿色描边。

### 核对图规范（chars/头图聚类/v4/）
文件名 `簇NNNN_判定XXX_N张[_pN].jpg` —— **一个判定组一张图**，同簇不同判定分开，
用户逐组回答即可。版面：标题（簇号/簇大小/本组判定/簇内判定分布/是否需分别回答）+
页码 + 组色带（颜色=人）+ 每格徽章（人 + 置信度）+ 绿边=已确认。

### 脚本
- `tools/util/build_v4_and_sheets.py` 建 v4 + 出分组图
- `tools/util/resweep_split.py` / `resweep_split3.py` 参数扫描（三种混簇口径）
- `tools/util/make_v4_overview.py` 出总览 md
- 坑：分组渲染时 `pred[i]` 必须用**全局下标**，用簇内位置会算错分组
"""
if '## 8. v4 分族' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))
