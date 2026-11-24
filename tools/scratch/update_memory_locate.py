# -*- coding: utf-8 -*-
"""记忆：OCR 空间匹配定位 + 最终优先级。"""
import io

COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'
c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 17. 名字定位的两种做法（2026-11-23 补充）

| 做法 | 数据源 | 特点 |
|---|---|---|
| 松（`name_locations.py`） | panels.jsonl 的 dialogue / page_summary | 命中多但含"讨论他"的页 |
| **准（`name_locate_ocr.py`）** | OCR 文本框中心 ∩ 画格 bbox | 命中少但确实是台词所在格 |

- 结论：**判"有没有画出来"要用准的那套** —— 周汝琦/孙亚/潘铁右/刘瓷 在台词里出现，
  但它们所在页面**头图数 = 0** → 是纯文字页（名单/字幕）上的名字，**不是画出来的角色**。
- 最终可视化角色优先级（按相关头图数）：
  **狗哥 183 / 明王 69 / 郑先生 48 / 索灵 28 / 老王 26 / 李大夫 24 / 炎帝 18**。
- 皇受 / 阿根 / 罗小黑 **在 OCR 里完全没出现** → 本作没有这些名字（别再假设是罗小黑战记）。
- 线索卡规范（`priority_final.py`）：**紫框 = 台词所在画格内的头图（最可能是他）**，
  灰框 = 同页其余头图（次要线索）。例：狗哥 183 张里只有 25 张在台词格内。
- 产物：`chars/名字线索/主要角色优先级_最终.jpg`、`chars/名字线索/<名字>_线索卡_第N页.jpg`
"""
if '## 17. 名字定位的两种做法' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))
