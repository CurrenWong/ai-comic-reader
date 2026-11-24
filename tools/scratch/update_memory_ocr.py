# -*- coding: utf-8 -*-
"""记忆：OCR 词频找角色 + 文档路径。"""
import io

COLD = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\cold\ai-reader-pipeline.md'
HOT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'

c = io.open(COLD, encoding='utf-8').read()
ADD = """

## 16. 用 OCR 台词词频找主要角色（2026-11-23，有效）

### 数据比原先记的好
`data/ocr.jsonl` **覆盖全部 1028 页**（933 页有字、8332 行、54097 字），
不是早先记的"只有 277 页有文字"。字段：page/file/lines[{text,conf,box,norm}]。

### 方法（`tools/util/ocr_names.py`）
1. jieba 分词 + 词性标注 → 取 `nr/nz`（人名/专名）；
2. 2–3 字 n-gram 兜底（排除常用词表）→ 能捞出昵称"狗哥"（45 次）；
3. 名字 → 画格（`data/panels.jsonl` 的 dialogue/page_summary）→ 头图
   （文件名 = 页_格_序号）→ 得到该角色的候选头图（`name_locations.py`）。

### 词频榜（台词里出现次数）
老君 117 ｜ 清凝 104 ｜ **狗哥 45** ｜ 蓝溪镇 43（地名）｜ **明王 19** ｜ 玄离 16 ｜
小清凝 12 ｜ **索灵 10** ｜ **郑先生 9** ｜ 周汝琦 9 ｜ 李大夫 6 ｜ 炎帝 6 ｜
老王 5 ｜ 孙亚 5 ｜ 潘铁右 5 ｜ 刘瓷 5 ｜ 无限 30（同形词，仅 25 页在对白里）

→ 头图关联：狗哥 63 张、明王 25 张、郑先生 15 张、老王 11 张、李大夫 10 张、
炎帝 9 张、索灵 7 张。

⚠️ **提到 ≠ 画的就是他**（可能只是别人在讨论），线索卡只作"找种子的入口"。

### 产物
- `chars/名字线索/主要角色词频榜.jpg`
- `chars/名字线索/<名字>_种子线索_第N页.jpg`（台词出现处对应的头图）
- **`docs/角色标注流程.md` + `docs/png/角色标注流程.png`** —— 完整方法文档
  （为什么不能聚类、三部件、词频找角色、圈人→扩样验证数字、标准操作顺序、文件索引）

### 顺带确认的坑
- `panels.jsonl` 的 `chars` 字段是 VLM 生成的 **unknown_1/unknown_2** 这类匿名标签
  （4023/4274 格非空，但不是真名字）→ 不能用来认人，但带外观描述可用作线索。
- 无限/玄离这类名字在台词里出现页数远多于词频（无限 120 页 vs 30 次）
  → 因为「无限大人」常作为称呼出现，统计时要看上下文。
"""
if '## 16. 用 OCR 台词词频找主要角色' not in c:
    c = c.rstrip() + ADD
io.open(COLD, 'w', encoding='utf-8').write(c)
print('冷文件：%.1f KB' % (len(c.encode('utf-8')) / 1024))

s = io.open(HOT, encoding='utf-8').read()
old = "- 细节（五种失败方法、HDBSCAN、标签证据、坑）→ `memory/cold/ai-reader-pipeline.md`"
new = ("- **找下一个角色**：用 OCR 台词词频（老君117/清凝104/狗哥45/明王19/索灵10…）\n"
       "  → 名字定位到画格与头图 → 人工圈种子 → 监督扩样（`chars/名字线索/`）。\n"
       "  完整方法文档 `docs/角色标注流程.md`\n"
       "- 细节（五种失败方法、HDBSCAN、标签证据、坑）→ `memory/cold/ai-reader-pipeline.md`")
assert old in s
s = s.replace(old, new)
io.open(HOT, 'w', encoding='utf-8').write(s)
print('MEMORY.md：%d 行 / %.1f KB' % (len(s.splitlines()),
                                     len(s.encode('utf-8')) / 1024))
