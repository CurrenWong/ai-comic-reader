# -*- coding: utf-8 -*-
"""记忆：空间重叠的证明 + seriation 方案 + 优先级表。"""
import io

COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'
HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 14. 未知角色为什么分不出来 + 替代方案（2026-11-23，用户反馈后重做）

### 结论：任何阈值都分不开"同一人"
| 空间 | 同人 p05 | 异人 p95 | 能否分开 |
|---|---|---|---|
| SigLIP-B | 0.786 | 0.900 | ✗ 重叠 |
| EVA02 | 0.391 | 0.540 | ✗ 重叠 |
| **融合** | **1.235** | **1.414** | ✗ 重叠（18% 的异人配对比最弱的同人配对还像） |

- 四人的组内相似度在 n=10/24/53/79 抽样下都稳定在 **1.42–1.43**（最低样本 1.306）
  → 公平参考；而未知池里任何"属性假设组"只有 1.08–1.23（**比异人还散**）→ 确实是混着多人。
- 试过的三条路都失败（都因上述重叠）：
  1. 聚类（SigLIP）→ 混人；2. 密度峰值 + 贪心去重（24 个模式，只有 2 个内聚度够）；
  3. 属性分层（colored_skin/mustache/动物耳等 11 个假设，内聚度全部 ✗）。
- 附带坑：`colored_skin` 在本作**全局高频**（池子平均 0.354、几乎每个模式都 0.3–0.8）
  → 不是判别特征；要用**富集倍数**（该模式该标签 ÷ 池子平均）而不是原始后验。

### 替代方案（已落地）
1. **seriation 排序分页**：把未知池按"相似脸相邻"排序（模式内用最近邻路径），
   同一个人的图会连续出现，人工扫描时一眼能看到边界。→ `chars/未知池排序/未知池_第NN页.jpg`
   （19 页 × 72 张，红框 = 新模式的开始）。
2. **优先级 = 规模 × 富集特异度**（排除全局高频标签）→ `chars/未知池排序/标注优先级.jpg`。
   当前第一名：**模式 3（73 张，mustache×6、beard×4）**= 最可能是一个角色（就是那个
   八字胡老者，我曾误认成老君）；其后是模式 7（19 张 facepaint×22、hat×5）、
   模式 13（10 张 purple_hair×22）、模式 19（6 张 green_hair×37、horns×11）。
3. **人工命名 → 监督扩样**：用户在排序页上圈出"这几张是同一个人"并命名，
   然后按第 13 节的三部件流程训练新类、自动扩样（监督法在这种数据上有效，聚类无效）。

### 脚本
`space_calibration.py`（空间对比）/ `find_modes.py`（密度模式）/ `attr_strata.py`（属性分层）/
`fair_reference.py`（公平参考）/ `char_hypotheses.py`（属性假设）/ `pool_seriation.py`（排序分页）/
`priority_rank.py` / `priority_rank2.py`（优先级）
"""
if '## 14. 未知角色为什么分不出来' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))

s = io.open(HOT, encoding='utf-8').read()
old = "- 细节（五种失败方法、HDBSCAN、标签证据、坑）→ `memory/cold/ai-reader-pipeline.md`"
new = ("- ⚠️ **未知角色无法自动分组**（空间重叠：同人 p05 1.235 < 异人 p95 1.414）→\n"
       "  改为 **相似脸相邻排序分页 + 人工命名 → 监督扩样**（`chars/未知池排序/`，19 页）\n"
       "- 细节（五种失败方法、HDBSCAN、标签证据、坑）→ `memory/cold/ai-reader-pipeline.md`")
if old in s:
    s = s.replace(old, new)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))
