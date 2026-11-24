# -*- coding: utf-8 -*-
"""把编码器实测与 v2 方案写进记忆（热层一行指针 + 冷层细节）。"""
import io

HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'

s = io.open(HOT, encoding='utf-8').read()
old = """- **唯一能用的自动方法 = 有监督归属**（`supervised_attr.py`，逐张 97.5%、逐簇留一 4/4）——
  **只排优先级，占比 <60% 不可信**；任何自动方法先留一验证。"""
new = """- **唯一能用的自动方法 = 有监督归属**（逐张 98.7%、逐簇留一 4/4）——
  **只排优先级，占比 <60% 不可信**；任何自动方法先留一验证。
- **聚类用 SigLIP-B、判定用 SigLIP-B⊕EVA02**（动画专用 tagger；无限 71%→86%）。
  EVA02 **不能聚类**（余弦空间不区分人）。v2 分族 = t=0.15+拆分 → **489 簇/未知 472**
  （旧 1458/1421），**簇号与旧不兼容**，见 `data/clusters/heads_v2_t015_eva02split.json`。"""
assert old in s
s = s.replace(old, new)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 7. 动漫专用编码器实测（2026-11-23，最新）

### 结论
**聚类仍用 SigLIP-B（EVA02 的余弦空间不能聚类），归属判定改用
「SigLIP-B ⊕ EVA02-r224 融合」→ 逐张 98.7%（无限 71%→86%），逐簇留一 4/4。**

### 编码器对比（159 个已确认样本留一）
| 编码器 | 逻辑回归 | 类中心 | 无限 | 备注 |
|---|---|---|---|---|
| SigLIP-B/16-224（基线） | 96.9% | 94.3% | 71% | 聚类用它 |
| WD tagger EVA02-L（448px） | 98.1% | 98.7% | 79–86% | 12.8 s/张，太慢 |
| WD tagger 标签后验 10861 维 | 98.7% | 98.7% | **86%** | 直接用标签概率 |
| **SigLIP-B ⊕ EVA02-r224 融合** | **98.7%** | **98.7%** | **86%** | **最终采用** |
| SigLIP-L/16-384 | 96.2% | 81.1% | 71% | 更大但没用 |
| WD tagger swinv2（256px） | 93.7% | — | 79% | 快 21 倍但精度掉 |
| EVA02 res=224 | 98.1% | 98.1% | **86%** | **1.4 s/张 → 全库 1.3 h，采用** |

- EVA02 聚类失败的原因：同一批样本上层次聚类，t=0.10 时 EVA02 特征切出 151 簇（召回 0.03），
  标签后验空间余弦距离几乎恒定（所有样本挤成 1 簇）。**不同人的 EVA02 特征相似度也很高。**
- 色彩预处理（灰度/白平衡/逐图标准化）无意义：头图 B−R 平均仅 −3.2，无系统性偏色；白平衡 +0.6。
- Danbooru 里有 `wuxian_(the_legend_of_luoxiaohei)`（633 张）、`luo_xiaohei`，
  但本作头图上后验极低（0.003）→ **本作角色不在 Danbooru 角色库里，别指望角色标签**。

### v2 分族方案（并行编号空间）
`data/clusters/heads_v2_t015_eva02split.json` — 层次聚类（cosine, average）
**t=0.15（相似度 0.85）** + 融合判定拆分（置信门 **0.7**、少数占比 **0.2**）。

| 指标 | 现状 t=0.10 | v2 |
|---|---|---|
| 簇总数 | 1458 | **489** |
| 未知簇（待人眼判断） | 1421 | **472** |
| 单张簇 | 899 | 216 |
| ≥6 张的簇 | 98 | 82 |
| P / R / F1 (BCubed) | 1.000 / 0.537 / 0.698 | **0.988 / 0.652 / 0.785** |
| 跨人簇 | 0 | 1（人工切一刀） |

参数扫描结论：t 0.12→0.16 × 置信门 0.6/0.7/0.8 × 少数占比 0.2/0.3，
最优 = t=0.15, conf=0.7, share=0.2（混簇 ≤1 且 F1 最高）；share=0.3 会把纯度打到 0.889。

逐簇留一（把被测簇整个剔出训练集）：1294→清凝 91%、1346→老君 100%、
1108→老君 100%、1153→玄离 62%（票型 <60% 不可信那条经验仍成立）→ **4/4 全过**。

### 模型与下载
- 模型落盘：`D:\\hf_cache\\models_local\\wd-eva02-large-tagger-v3`（1.2 GB）、
  `D:\\hf_cache\\models_local\\siglip2-large-384`（3.4 GB，实为 SigLIP v1 架构）。
- 全库 EVA02 嵌入已算完：`data/tmp/emb_eva02_r224.npy`（3414×1024）。
- **坑**：`huggingface_hub` 在本机报 `CERTIFICATE_VERIFY_FAILED` → **改用 urllib 直取**
  （系统证书链正常）；hf-mirror 的 API 被限流（403/401），文件直取可用；
  `google/siglip2-large-patch16-384` 仓库名是 siglip2 但权重是 v1 架构（要用 `SiglipModel`）。
- EVA02 是 **patch14**（不是 16），降分辨率要同步改 `new_size=res//14` 并插值 pos_embed。
- WD tagger 装载：`timm.create_model(arch, pretrained=False, num_classes=10861, swiglu_mlp=True)`。
"""
if '## 7. 动漫专用编码器实测' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))
