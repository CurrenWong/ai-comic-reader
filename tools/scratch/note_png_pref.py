# -*- coding: utf-8 -*-
"""记录「报告一律发 PNG，不发 md」这条偏好（MEMORY.md + 仓库 AGENTS.md）。"""
import io

AG = r'D:\Project\AI_comic_reader\AGENTS.md'
s = io.open(AG, encoding='utf-8').read()
add = """
## 交付偏好：报告发 PNG，不发 md（2026-11-23 用户要求）

**凡是给用户看的报告，一律渲染成 PNG 再发，不要直接发 .md 文件。**

```bash
python tools/util/md2png.py --all              # 渲染 chars/ 与 chars/头图聚类/ 的全部报告
python tools/util/md2png.py chars/头图聚类/清单.md   # 单个文件
```

- 输出到 md 同级的 **`png/` 子目录**（例如 `chars/头图聚类/png/清单.png`），
  **不要**放在 md 旁边 —— 否则会和「图表版 PNG」（`chars/真值表.png`、
  `chars/头图分族统计.png`、`簇相似度矩阵.png`、`真值表验证.png`）撞名。
- 用系统 Edge/Chrome（Playwright `executable_path`）整页截图，1.5 倍缩放，
  128 色量化压体积（文本文档压缩后通常 100–700 KB）。
- 超过 Chrome 截图高度上限（约 16000 px）时自动分页为 `_p1/_p2…`；
  分页截图必须同时传 `full_page=True` 和 `clip=`，否则报
  "Clipped area is either empty or outside the resulting image"。
"""
if '交付偏好：报告发 PNG' not in s:
    io.open(AG, 'w', encoding='utf-8').write(s.rstrip() + '\n' + add)
    print('AGENTS.md 已记录')

M = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(M, encoding='utf-8').read()
old = '- 交付物：`chars/真值表.md/.png`'
new = ('- **交付偏好：给用户的报告一律渲染成 PNG 再发，不要直接发 .md**'
       '（`python tools/util/md2png.py --all`，输出到 md 同级的 `png/` 子目录）。\n'
       '- 交付物：`chars/真值表.md/.png`')
if '交付偏好：给用户的报告一律渲染成 PNG' not in s and old in s:
    io.open(M, 'w', encoding='utf-8').write(s.replace(old, new))
    print('MEMORY.md 已记录')
else:
    print('MEMORY.md 跳过（已存在或未匹配）')
