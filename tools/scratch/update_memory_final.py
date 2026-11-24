# -*- coding: utf-8 -*-
"""把「三部件定位」等关键结论与 html2png 工具写进记忆。"""
import io

HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'

s = io.open(HOT, encoding='utf-8').read()
old = "- **标注走「原型」路线**（非聚类）：每人 12 张代表照 → 最近原型判定 + margin 弃权；角色卡在 `chars/角色卡/`。直给 2198 张(留一 99.3%)，待人眼 1216 张，疑似新角色 1101 张。"
new = ("- **三部件分工（最终定型）**：**判定**用融合分类器（LOO 98.7%，分歧时 7/7 全对）｜"
       "**路由**用原型 margin（≥0.12→100%、≥0.04→99.3%）｜**证据**用 Danbooru 标签后验。"
       "原型判定本身**滥判无限**（全库 1082 张 vs 分类器 580）不可用；"
       "分类器置信度**校准差**（159 张里 138 张 ≥0.95）不可当路由。\n"
       "  直给 2198（64%）/ 待人眼 1216（36%）/ 红框 360（两法分歧，按分类器改判）/ 疑似新角色 1101。")
assert old in s, 'hot 没匹配'
s = s.replace(old, new)
old2 = "- 报告一律 **HTML→PNG** 交付，不发 md"
if old2 in s:
    s = s.replace(old2, "- 报告一律 **HTML→PNG** 交付，不发 md（自定义页面/流程图用 "
                       "`tools/util/html2png.py`，报告用 `md2png.py`）")
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 13. 三部件最终定型 + 一批踩过的坑（2026-11-23）

### 定型：谁负责什么
| 部件 | 用什么 | 留一验证 | 结论 |
|---|---|---|---|
| **判定**（给标签） | SigLIP-B ⊕ EVA02-r224 融合 + 逻辑回归 | **98.7%** | 分歧时 7/7 全对 → 以它为准 |
| **路由**（要不要人看） | 原型最近邻的 margin | ≥0.12→100%(覆盖84%)；≥0.04→99.3% | 唯一可用的不确定性信号 |
| **证据**（凭什么） | Danbooru 标签后验 | headband 老君 0.46、purple_eyes 玄离 0.17 | 给人肉眼核对 |

### 坑 1：原型判定滥判无限
全库原型给无限 **1082 张**，分类器只给 **580 张**；清凝 1061→1791（+730）。
根因：无限只有 18 张锚点 → 12 个原型几乎覆盖它全部样本 → 在特征空间里成了"大网"。
**教训：锚点极少的类，k-medoids 原型会退化成"宽网"，不能再当判定器。**

### 坑 2：分类器的置信度不能当弃权信号
LOO 159 张里 **138 张置信 ≥0.95**，判错时也很自信（校准差）。
≥0.6 覆盖 99% 准确 98.7%；≥0.95 覆盖 87% 准确 99.3% → 过滤只丢覆盖不涨准确。

### 坑 3：支撑度标的是"图难"不是"标错"
橙框（支撑度 < 该角色已确认样本 p05）在你的锚点上 **10 张 0 错**；
且橙框图边长中位 183px vs 无旗 246px（远景/侧脸/被气泡挡）→ 是难图。
触发率 26.6% 而非 5%，因为阈值取自**清晰锚点**的分位，而直给区含大量非典型图。
**真正有信号的是"红框"= 原型与分类器分歧**（锚点上 2 张 2 错），
红框 360 张里 `无限→清凝` 占 **220 张（61%）**。

### 数字速查
- 直给 2198（margin≥0.04）/ 待人眼 1216 / 红框 360 / 疑似新角色 1101
- 分类器判定分布（全库）：清凝 1791 / 老君 621 / 无限 580 / 玄离 422
- 原型判定分布（全库）：清凝 1061 / 老君 768 / 无限 1082 / 玄离 503

### 工具与产物
- **`tools/util/html2png.py`** —— 任意 HTML（含内联 SVG）→ 整页 PNG，
  自定义流程图/版式用它；普通报告仍用 `md2png.py`。都输出到同级 `png/`。
- 流程图三页：`chars/流程图/{1_术语与总览,2_走过的路,3_现有流程与建议流程}.html` + png/
- 红框复核卡：`chars/红框复核/红框复核_p1..p3.jpg`（每行：待判图｜分类器判定代表照｜原型判定代表照）
- 分析脚本：`explain_support(_report).py` / `red_review_cards.py` /
  `recalibrate_clf_primary.py` / `calibrate_clf.py` / `final_calibration.py` /
  `final_positioning_report.py` / `spotcheck_direct.py` / `dual_signal_spotcheck.py`
- 坑：`calibrate_clf.py` 一开始漏了 `StandardScaler` → 准确率假掉到 59.1%（融合特征必须标准化）
"""
if '## 13. 三部件最终定型' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))
