# -*- coding: utf-8 -*-
"""把 P0-5 试点的根因与踩坑固化进 docs（零成本、防重犯）。"""
import io
import os
from datetime import datetime

os.chdir(r'D:\Project\AI_comic_reader')

SEC = '''

## 八、v5–v7 修正：找到"准确度差"的根因（2026-11-26）

### 根因：**域不匹配（domain shift）**

| | 切头（`step06_heads.py` → `chars/temp/heads_v4`） | 我第一版框图（`pilot5_joint.py`） |
|---|---|---|
| 输入 | **整页图**（原分辨率） | panel 裁图（整页再缩一层） |
| prompt 目标 | **只框头**，6 条硬约束（含发不含肩 / 宽≤高×1.2 / 远景小人也要框 / 不框气泡） | 框**整个人**，且一次要 place+time+people+lines+events 四类输出 |
| 裁剪 | 裁完 **resize ×3（LANCZOS）** 再存 | 取人物框**上 55%** 直接裁 |
| 实测尺寸（同页同格 p48 格1） | `0048_1_1.jpg` **286×254** | `294×120` / `81×44` / `63×44` |

SigLIP 的 229 条锚点全由前者算出；用后者 query → 分布不匹配。
实测那 79 张伪头图：相似度中位 0.897、P10 0.814，**96% 都能以 ≥0.80 触到某个已命名锚点，但多数是错角色**。

**修正后（改用紧裁剪头图，域一致）**：五页**每页都正确捞到焦点角色**——
p236 老君4张 / p48 清凝2张 / p718 无限4张 / p875 玄离1张 / p957 明王3张。
对照旧法在该 5 页给出「玄离32 清凝17」的纯噪声分布。

### 附带发现：VLM 自报人物框不可靠

VLM 指派的说话人身份与紧裁剪头图身份集合 **分歧 25 : 10（71%）**；
heads_v4 每页只覆盖 3–14 个头，而 VLM 声称 11–21 人（p718 认了 17 个）→ **既漏又不准**。

**所以正确架构**：人脸清单唯一来源 = heads_v4 紧裁剪头图；身份 = SigLIP 全库检索 + 标签传播；
VLM 只做「在给定的 N 张头图 + 该格图 + 台词条件下，哪张脸在说」——**不再让它自报 bbox**。

## 九、三条持久化教训（写给未来的自己）

1. **`data/heads.jsonl` 里有 `bbox_in_panel`**（格内归一化 x1,y1,x2,y2）——想知道某个头图在格里的位置，读这里，不要靠 VLM 重框、也不要模板匹配。
   - 但它的 `(page, panel, i)` 键与 `heads_v4` 文件名**不同源** → **按文件名匹配**（`chars/heads/p0236_3_1.jpg` → `0236_3_1`），覆盖 18/35；
   - 第二坐标源：**`data/tmp/heads_full.jsonl`**（补 2533 条后 → **35/35 全覆盖**）。
2. **任何"检索锚点库"的 query 必须与锚点同分布**。锚点是紧裁剪头图，就别拿人物框裁出来的图去查——先对齐裁剪口径（含放大倍数），再谈算法。
3. **本机 `torchaudio` 原生库加载失败（WinError 127）会连累 `transformers` 导入**；仓库原有的 `stub_torchaudio` 已不存在，用最小替身绕过：
   ```python
   import sys, types, importlib.machinery
   m = types.ModuleType('torchaudio')
   m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
   m.__version__ = '2.6.0'
   sys.modules['torchaudio'] = m   # 必须在 import transformers 之前
   ```

## 十、印像版本沿革（给判定用）

| 版本 | 标注方式 | 身份来源 | 框位置来源 | 结果 |
|---|---|---|---|---|
| v4 | 框上标身份（人物框） | VLM 人物框裁头 → 域不匹配 | VLM 自报 | 不可信 |
| v5 | 格顶摆一排小头图 | **紧裁剪头图（域一致）** | — | 身份对，但用户认为不便判定 |
| **v7** | **格图上画线框 + 框边标名字** | **紧裁剪头图（域一致）** | `bbox_in_panel` | **35/35 全部有框** ← 当前交付 |
'''
p = 'docs/P0试点报告_5页.md'
io.open(p, 'a', encoding='utf-8').write(SEC)
print('已补入 %s（+%d 行）' % (p, len(SEC.splitlines())))

F = '''

## 2026-11-26 · P0-5 试点：域不匹配是"认人准确度差"的根因

- **现象**：用 VLM 自报的人物框裁出"头图"去 SigLIP 检索，5 页 79 人只有 9 人有身份，
  且分布荒谬（玄离 32 / 清凝 17）——一度被误判为"锚点覆盖率只有 6.8%"。
- **真因**：**域不匹配**。锚点（`chars/temp/heads_v4`）是「整页图输入 + 只框头 prompt + 裁后 ×3 放大」的产物；
  我的 query 是「panel 裁图输入 + 人物框上 55% + 不放大」的产物。同页同格实测尺寸 286×254 vs 294×120。
- **修正**：query 改用 heads_v4 的**紧裁剪头图**（同分布）→ 五页**每页都正确捞到焦点角色**
  （老君@236、清凝@48、无限@718、玄离@875、明王@957），零 API 成本（嵌入已在库）。
- **同时否证**：VLM 自报的人物框**既漏又不准**（与紧裁剪法身份分歧 25:10；heads_v4 每页 3–14 头 vs VLM 声称 11–21 人）
  → 架构应改为「人脸清单只认 heads_v4；VLM 只做"给定候选中选说话人"」。
- **位置坐标来源**：`data/heads.jsonl` 的 **`bbox_in_panel`**（按文件名匹配），
  以及第二源 `data/tmp/heads_full.jsonl`（补齐后 35/35 头都有框）。
- **教训**：先对齐裁剪口径，再谈算法；**检索库的 query 必须与锚点同分布**。
'''
p2 = 'docs/FINDINGS.md'
io.open(p2, 'a', encoding='utf-8').write(F)
print('已补入 %s（+%d 行）' % (p2, len(F.splitlines())))
