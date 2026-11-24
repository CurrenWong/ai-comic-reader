# -*- coding: utf-8 -*-
"""记忆：标签后验零成本技巧 + 证据表 + 待人眼队列（按实际文本改写）。"""
import io

HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'

s = io.open(HOT, encoding='utf-8').read()
old = ("- **标注走「原型」路线**（非聚类）：每人 12 张代表照 → 最近原型判定 + margin 弃权；"
       "角色卡在 `chars/角色卡/`。直给 2202 张(留一 99.3%)，待人眼 1212 张，疑似新角色 1101 张。")
new = ("- **标注走「原型」路线**（非聚类）：每人 12 张代表照 → 最近原型判定 + margin 弃权；"
       "角色卡在 `chars/角色卡/`。直给 2198 张(留一 99.3%)，待人眼 1216 张，疑似新角色 1101 张。\n"
       "- **每张头图都有证据**：Danbooru 标签后验可从 EVA02 特征**零成本**算出"
       "（tagger 头是线性层）→ 额带=老君、紫眼=玄离。证据表 `data/tmp/labeled_with_evidence.json`，"
       "待判队列 `data/tmp/待人眼队列.csv`。")
assert old in s
s = s.replace(old, new)
old2 = "- VLM 描述会不准（冲突以用户为准）；本机模型看不了图。细节 → `memory/cold/ai-reader-pipeline.md`"
new2 = ("- VLM 描述会不准（冲突以用户为准）；但**我能用 `view_image` 直接看图**，"
        "可自查拼图。细节 → `memory/cold/ai-reader-pipeline.md`")
assert old2 in s
s = s.replace(old2, new2)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 11. 标签后验零成本技巧 + 带证据的标注表（2026-11-23）

### 技巧：tagger 的头是线性层 → 全库标签后验不用重跑模型
WD tagger = EVA02 骨干 + 10861 维线性分类头。已有全库 EVA02 特征后：
`LOG = Fe @ head.weight.T + head.bias` → `sigmoid` → **3414×10861 的标签后验，秒级算完**。
（tagger 原本 448px 跑 159 张要 34 分钟；这里用的是 res=224 的特征。）
产物 `data/tmp/tag_prob_r224.npy`（float16）。

### 标签作为"证据"非常强（已确认样本中位数）
| 标签 | 清凝 | 老君 | 无限 | 玄离 |
|---|---|---|---|---|
| headband（额带） | 0.006 | **0.455** | 0.071 | 0.004 |
| purple_eyes（紫眼） | 0.004 | 0.003 | 0.002 | **0.168** |
| black_hair | **0.758** | 0.032 | 0.083 | 0.231 |
| yellow_eyes（琥珀眼） | 0.327 | 0.005 | **0.444** | 0.002 |
| brown_eyes | 0.184 | 0.451 | **0.646** | 0.223 |
| fangs（尖牙） | 0.003 | 0.001 | 0.001 | **0.140** |
| beard | 0.002 | 0.040 | 0.002 | 0.001 |

⚠️ tagger 的"发色"命名不可靠（brown_hair 会覆盖深蓝发），要用**相对差**而不是绝对值。
⚠️ 标签规则**单独当分类器只有 88.1%**（224px 下 tagger 偏弱）→ 定位成"证据"而不是判定器。

### 原型判定 + 证据（最终形态）
- 全库判定 vs 用户已确认 159 张：**95.6%** 一致；**margin≥0.04 的 146 张里 98.6%**。
- 7 张矛盾**全部落在 margin 最小的那些**（0.007–0.082）→ margin 能把错标圈出来。
- 每张头的证据写成「标签=后验(他人中位)」格式，可直接肉眼复核。

### 产物
- `data/tmp/labeled_with_evidence.json` —— 全库 3414 张：判定/次选/margin/maxsim/证据/已确认真值
- `data/tmp/待人眼队列.csv` —— 1216 张待人眼，**按不确定度升序**（最该人眼的在最前）
- `chars/角色卡/待人眼队列_前24.jpg` —— 带证据的待判卡
- 脚本 `tag_attributes.py` / `rule_labeler.py` / `evidence_labels.py` / `final_evidence_pack.py`
- 坑：`clf.classes_` 按 Unicode 排序，不是 PEOPLE 的自定义顺序 → 打印权重要对齐
"""
if '## 11. 标签后验零成本技巧' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))
