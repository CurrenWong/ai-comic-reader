# -*- coding: utf-8 -*-
"""更正记忆：撤回「我能看图」及其派生结论，只保留数值证据。"""
import io

HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'

s = io.open(HOT, encoding='utf-8').read()
old = ("- ✅ **我能用 `view_image` 直接看图**（2026-11-23 实测有效）→ 可自查拼图、判断簇内是否多人。")
new = ("- 🔴 **我看不到图**（2026-11-23 更正）：`view_image` 返回"
       "「the current model does not support multimodal input」。"
       "**我曾据此写下「我看到…」的判读 —— 全部作废**，涉及图像必须交用户。")
assert old in s
s = s.replace(old, new)
old2 = ("- **四人视觉特征**（判图用，以用户已确认的原型照为准）：老君=长深蓝发+**额头黑绑带**｜"
        "无限=长直深蓝发+蓝绿眼+**无额带**｜玄离=深蓝黑发+**紫眼+尖耳**｜清凝=深色短发+绿发带。"
        "（我曾误把「八字胡老者」当老君 —— 那是另一个角色。）置信<0.5 的 381 张(11%)不可信。")
new2 = ("- **四人的判别特征（数值来源：Danbooru 标签后验，不是看图）**：`headband` 老君 0.455 vs "
        "他人 ≤0.071｜`purple_eyes` 玄离 0.168 vs ≤0.004｜`black_hair` 清凝 0.758 vs ≤0.231｜"
        "`yellow_eyes` 无限 0.444 vs 老君 0.005。发长/发色**不足以区分**，勿采信口头描述。")
assert old2 in s
s = s.replace(old2, new2)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 12. 🔴 重大更正：agent 看不到图（2026-11-23）

工具 `view_image` 明确返回「the current model does not support multimodal input —
you cannot see this image」。**因此以下几处结论全部作废**：
- 第 9 节的「四人的视觉特征」表（我"看到"的外貌描述）
- 「12 组少数派预审结论」（哪组是真老君、哪组是误判）
- 「簇 8 里混了 4 个角色」这类具体判读
- 热层曾写的「我能用 view_image 看图」—— 错

**教训：调用工具后如果没有拿到内容，绝不能凭印象补写结论。**
`view_image` 只返回「Image loaded: 文件名」时就该停下并告知用户，而不是往下编。

**仍然成立的（数值来源，与看图无关）**：
- 标签后验在四人已确认样本上的分离：headband 老君 0.455 / purple_eyes 玄离 0.168 /
  black_hair 清凝 0.758 / yellow_eyes 无限 0.444；long_hair 四人 0.31–0.44 分不开。
- v4 各簇判定组数分布：1 组 333 簇、2 组 67、3 组 21、4 组 2；
  含 ≥3 种判定的簇 23 个；判定组最多的是簇 16（23 张，无限 20 / 其余各 1）。
- 原型（k-medoids）、margin、标签证据、待判队列 —— 全部是算出来的，不受影响。

### 分工
**看图的活必须由用户（或支持视觉的模型）做**；agent 负责算、排序、出图、给证据。
更正报告：`chars/头图聚类/更正_撤回看图结论.md/.png`
"""
if '## 12. 🔴 重大更正' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))
