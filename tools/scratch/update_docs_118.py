# -*- coding: utf-8 -*-
"""更新 MEMORY.md 的项目状态（真值表 118 条）与 FINDINGS.md 的经验教训。"""
import io
import os
import re

MEM = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(MEM, encoding='utf-8').read()
old = '- **唯一真值表 = `data/truth_final.json`**（48 条：清凝10 / 老君10 / 无限18 / 玄离10）。'
new = ('- **唯一真值表 = `data/truth_final.json`**（**118 条：清凝80 / 老君10 / 无限18 / 玄离10**，'
       '2026-11-23 起）。清凝多出的 70 张来自用户复核 SigLIP 簇 1294 后确认。')
if old in s:
    s = s.replace(old, new)
elif '48 条：清凝10' in s:
    s = re.sub(r'- \*\*唯一真值表 = `data/truth_final\.json`\*\*（[^）]*）。', new, s)
io.open(MEM, 'w', encoding='utf-8').write(s)
print('MEMORY.md 已更新')

F = r'D:\Project\AI_comic_reader\docs\FINDINGS.md'
s = io.open(F, encoding='utf-8').read()
add = """
---

## 教训：拼图静默截断（2026-11-23）

出核对拼图时用了固定 12 列 × 6 行 = 72 的上限且**没在标题里说明**，
结果一个 75 张的簇只显示了前 72 张，用户按"都看到了"回答 —— 差点把 3 张没看过的
图当成用户确认。**固定**：`sheet()` 自动分页（文件名加 `_pN`），标题必写
「第 i/N 页，第 a–b 张，共 M 张」。凡是要交给用户肉眼判断的图，**不能静默裁剪**。

## 清凝样本扩充后的口径变化（2026-11-23）

用户确认 SigLIP 簇 1294（75 张里 70 张）为清凝 → 真值表清凝 10 → 80 张，总 118 条。
复验：SigLIP 1-NN 91.5% / 类中心 92.4%、CLIP 87.3%、DINOv2 82.2%。
**但这轮数值虚高、不可与 48 锚点轮的 79.2% 比较**：清凝新增的 70 张来自同一簇，
是近重复样本，留一验证必然自相似。真实变化是**混淆方向反转**：
现在主要是「老君被判成清凝」（DINOv2 6/10、CLIP 1/10、SigLIP 1/10），
因为清凝类中心变成 80 样本的大吸引子。**结论：扩样本要成簇地扩，但要记住
同簇样本进锚点会同时抬高分数、掩盖泛化能力。**
"""
if '教训：拼图静默截断' not in s:
    io.open(F, 'w', encoding='utf-8').write(s.rstrip() + '\n' + add)
    print('FINDINGS.md 已追加')
