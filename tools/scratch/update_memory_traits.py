# -*- coding: utf-8 -*-
"""把视觉特征表 + 低置信结论写进记忆（这是以后判图最值钱的东西）。"""
import io

COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'
HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 9. 四人的视觉特征（2026-11-23 agent 看图实测，最有价值的资产）

| 人 | 视觉特征 | 可靠度 |
|---|---|---|
| **老君** | 八字胡 + **额头红点** + 发髻/灰发 | 极高（最好认） |
| **玄离** | 深蓝/紫长发 + **紫色眼睛** + **尖耳** | 高 |
| **清凝** | 黑发 + **绿色发带/头绳** + 圆脸大眼 | 中高 |
| **无限** | 深色短发 + **额头绑带** + 琥珀/棕色眼 | 中（易与老君混） |

- 之前 VLM 描述只提"白带/黑带"是因为描述太粗 —— 图里这些特征其实非常明显。
- ⚠️ 但**别只靠单一特征**：簇 12 里混进清凝的 2 张就是靠"绿色发带"认出来的，
  而簇 45 的老君(八字胡+红点)还被分类器误判成玄离。

### 12 组少数派预审结论
- 12 组里 **9 组是低置信误判**（置信 0.34–0.55），真正混人的只有 3 处：
  簇 2 的「无限」组（6 张里至少 3 种人：灰发发髻男/粉发/蓝发紫眼）、
  簇 12 的「清凝」2 张（真清凝，应归清凝簇）、
  簇 45 的「老君」2 张（真老君，判对了只是被拆出来）。
- **低置信头图不可信**：全库 381 张（11%）置信 <0.5；
  无限 21%、玄离 17%、老君 9%、清凝 7%（无限最不可信）。
  拼图里置信<0.5 的格子已改为**灰色徽章 + 标「低·某人」**。

### 产物
- `chars/头图聚类/v4_少数派复核.jpg` —— 12 组少数派拼成一张，一次性复核用
- `chars/头图聚类/v4混人簇视觉预审.md/.png` —— 逐组判读表 + 视觉特征表
- 脚本 `tools/util/list_real_mixed.py` / `make_minority_review.py` / `make_visual_review.py`
"""
if '## 9. 四人的视觉特征' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))

s = io.open(HOT, encoding='utf-8').read()
old = "- ✅ **我能用 `view_image` 直接看图**（2026-11-23 实测有效）→ 可自查拼图、判断簇内是否多人。"
new = ("- ✅ **我能用 `view_image` 直接看图**（2026-11-23 实测有效）→ 可自查拼图、判断簇内是否多人。\n"
       "- **四人视觉特征**（判图用）：老君=八字胡+额头红点｜玄离=深蓝紫发+紫眼+尖耳｜"
       "清凝=黑发+绿色发带｜无限=额带+琥珀眼。置信<0.5 的 381 张(11%)不可信。")
assert old in s
s = s.replace(old, new)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))
