# -*- coding: utf-8 -*-
"""收尾：撤掉未成立的修复假设，补记审计结论。"""
import io
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

for f in ('tools/pipeline/head_crop.py', 'tools/util/repair_heads.py'):
    if os.path.exists(f):
        subprocess.run(['git', 'mv', f, 'tools/scratch/' + os.path.basename(f)],
                       capture_output=True)
        print('移到 scratch：', os.path.basename(f))

p = 'docs/FINDINGS.md'
t = io.open(p, encoding='utf-8').read()
if '坐标越界审计' not in t:
    t += """
## 坐标越界审计（2026-11-22）

模型虽然被要求输出 0-1000 归一化，实际返回的是**像素坐标**，而所有代码都按 /1000 处理：

| 数据 | 正常 | 越界(x+w>1000 或 y+h>1000) | 最大 y+h |
|---|---|---|---|
| `panels.jsonl` 的格 bbox | 337 | **905 / 1242（73%）** | 1790 |
| `heads.jsonl` 的人头 bbox | 1579 | **2229 / 3808（59%）** | 1964 |

后果：格裁图越界后 PIL 用黑色填充 → 人头裁图平均 37% 纯黑、2103 张黑边 >30%。

已排除的做法：把 bbox 当 big 图像素处理（离线重算 3807 张，平均纯黑 37%→4.7%，
但人工看仍偏位，且格框本身就超范围）→ 属治标，未采纳，代码移到 `tools/scratch/`。

待验证的假设：格 bbox 是「页面 ×3」空间的像素（1557×2253），人头 bbox 是「格裁图 ×2」
空间的像素。若成立，重算公式为 `归一化 = 值 / (原图尺寸 × 放大倍数) × 1000`。

诊断脚本：`tools/util/audit_coords.py`、`diag_coord.py`、`draw_boxes.py`
（最后一个会把两种假设的框画在整格图上，肉眼即可判对错）。
"""
    io.open(p, 'w', encoding='utf-8').write(t)
    print('FINDINGS.md 已补记')

# 清理临时图
for f in ('data/tmp/before_after.jpg', 'data/tmp/ba2.jpg', 'data/tmp/viewer_top.png'):
    pass
