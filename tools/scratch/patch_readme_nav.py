# -*- coding: utf-8 -*-
"""README 顶部加导航：仓库结构与工作规则。"""
import io

p = 'README.md'
s = io.open(p, encoding='utf-8').read()

block = """
## 目录导航

- [`docs/REPO.md`](docs/REPO.md) — **仓库结构说明**：每个目录放什么、作用、哪些是临时脚本、哪些路线已失败
- [`AGENTS.md`](AGENTS.md) — **工作规则**：硬规矩、脚本命名、已知坑、身份判定优先级、跑批前算账、收尾清单

一句话流程：
`EPUB → 页面归一化 → OCR → 视觉结构化 → 气泡挂格 → 人物聚类/命名 → 逐页要点 → 章摘要`

"""

if '目录导航' not in s:
    lines = s.split('\n')
    # 插到第一个 "## " 小节之前
    idx = next((i for i, l in enumerate(lines) if l.startswith('## ')), len(lines))
    s = '\n'.join(lines[:idx]) + block + '\n'.join(lines[idx:])

io.open(p, 'w', encoding='utf-8').write(s)
print('README updated')
