# -*- coding: utf-8 -*-
"""更新 AGENTS.md 与 docs/FINDINGS.md：记录唯一真值表与老君↔无限的结论。"""
import io
import os

os.chdir(r'D:\Project\AI_comic_reader')

AGENTS_ADD = """## 唯一真值表

- **`data/truth_final.json` 是唯一权威真值表**（2026-11-23 用户确认，34 条：
  清凝10 / 老君10 / 玄离10 / 无限4）。
- 旧的 K 簇真值表、v2/v3 候选表**一律作废**，已挪进 `data/_superseded/`，不要引用。
- 生成脚本：`tools/util/make_truth_final.py`；可读版：`chars/真值表.md`。
- 参考图（用户上传的无限样张）：`data/refs/wuxian_L1..L4.jpg`。

"""

FINDINGS_ADD = """
## 终版：唯一真值表只有 34 条（2026-11-23）

反复折腾后，用户拍板：**以他上传的确认图为准**，其余全部作废。

- 清凝 10 张 / 老君 10 张 / 玄离 10 张 —— 取自 commit 679ac59 的种子集（用户确认图）
- 无限 4 张 —— 用户另行上传的参考图（白额带 + 绿/青瞳 + 深蓝发）
- 合计 34 条 → `data/truth_final.json`（唯一权威），旧表挪进 `data/_superseded/`

### 老君 ↔ 无限：为什么模型永远分不开（血泪）

1. 两人都是深蓝发 + 蓝瞳 + 额饰，**文本描述几乎逐字相同**。
2. 用户指出「无限的框里基本都是老君」后，用他上传的参考图做同角色检索：
   **老君的最高相似度(0.908)反而高于无限(0.903)** —— CLIP 根本分不出这两人。
3. 唯一有效的区分是**额带颜色**：白带/白纹/银饰 → 无限；黑带 → 老君。
   但 VLM 描述里「白带/黑带」几乎不出现（全库只有 43 张提到白带），
   规则覆盖率极低。
4. 结论：**这一对只能人眼认**，模型（CLIP/DINOv2/SigLIP + 属性规则）一律放弃，
   不要再在这上面投时间。留一准确率天花板：老君 80%、无限 70%。
"""

f = 'AGENTS.md'
s = io.open(f, encoding='utf-8').read()
if '唯一真值表' not in s:
    s = s.replace('## 数据', AGENTS_ADD.strip() + '\n\n## 数据')
    io.open(f, 'w', encoding='utf-8').write(s)
    print('AGENTS.md 已更新')

f2 = 'docs/FINDINGS.md'
s2 = io.open(f2, encoding='utf-8').read()
if '终版：唯一真值表' not in s2:
    io.open(f2, 'w', encoding='utf-8').write(s2 + FINDINGS_ADD)
    print('FINDINGS.md 已更新')
