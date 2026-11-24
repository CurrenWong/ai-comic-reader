# -*- coding: utf-8 -*-
"""热层瘦身：AI漫画解读段落压缩 + 清掉自相矛盾的旧句 + 更新项目状态表行。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()
before = (len(s.splitlines()), len(s.encode('utf-8')) / 1024)

i = s.find('## AI漫画解读（D:\\Project\\AI_comic_reader）')
assert i > 0, '找不到段落'
assert 'view_image' in s[i:], '段落识别有误'
HOT = """## AI漫画解读（D:\\Project\\AI_comic_reader）

- 真值表 `data/truth_final.json`（163 条）；头图 `chars/temp/heads_v4/`（3414 张）。
- **三部件定型**：判定 = 融合分类器（SigLIP-B⊕EVA02，LOO **98.7%**，分歧时 7/7 全对）｜
  路由 = 原型 margin（≥0.12→100%）｜证据 = Danbooru 标签后验（额带→老君 0.46、紫眼→玄离 0.17）。
  分区：直给 2198 / 待人眼 1216 / 红框 360（两法分歧，按分类器改判）/ 疑似新角色 1101。
- 聚类（v4，`heads_v4_t016_groupsplit.json`，t=0.16+拆分 → 423 簇）已降为辅助；
  旧 1458/489/408 编号作废。EVA02 能判定**不能聚类**；原型判定**滥判无限**（1082 vs 580）；
  分类器置信度**校准差**不可当路由。**任何自动方法先留一验证。**
- 🔴 **我看不到图**（`view_image` 返回 model does not support multimodal input）
  → **看图的活只能交用户**；我曾据此写的「我看到…」判读已全部作废。
- 细节（五种失败方法、HDBSCAN、标签证据、坑）→ `memory/cold/ai-reader-pipeline.md`
"""
s = s[:i] + HOT

# 更新项目状态表那一行
old_row = '| AI漫画解读 | 真值表 163 条 / 1458 簇 / 已确认 37 簇；有监督归属是唯一可用自动法（只排优先级） | `ai-reader-pipeline.md` |'
new_row = ('| AI漫画解读 | 真值表 163 条 / 头图 3414；三部件定型（分类器判定 98.7% + '
           'margin 路由 + 标签证据）；直给 2198 / 待人眼 1216 | `ai-reader-pipeline.md` |')
assert old_row in s, '项目状态行没匹配'
s = s.replace(old_row, new_row)
io.open(P, 'w', encoding='utf-8').write(s)
after = (len(s.splitlines()), len(s.encode('utf-8')) / 1024)
print('热层 %d 行 / %.1f KB  →  %d 行 / %.1f KB（上限 200 行 / 20 KB）'
      % (before[0], before[1], after[0], after[1]))
print('矛盾句已清除：', '我能用 `view_image` 直接看图' not in s)
