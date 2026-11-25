# -*- coding: utf-8 -*-
"""去掉文档里硬编码的"tools/util 有 N 个脚本"，改为指向目录本身。"""
import io
import os
import shutil

os.chdir(r'D:\Project\AI_comic_reader')
REPL = [
    ('| `tools/util/` | 28 个**当前在用**脚本（见第二节） |',
     '| `tools/util/` | **当前在用**脚本（逐个说明见第二节；数量以目录为准，不硬写） |'),
    ('## 二、`tools/util/` —— 当前在用（28 个，每个一句话）',
     '## 二、`tools/util/` —— 当前在用脚本（每个一句话；数量以目录为准）'),
    ('> 当前 `tools/util/` 共 **28 个**脚本，全部在上表有说明。',
     '> 上表即 `tools/util/` 的**全部**在用脚本，每个都有说明；'
     '`ls tools/util/*.py` 应为上表所列（数量会随工作增删，故不在此硬写）。'),
    ('- `tools/util/` 只留**当前在用的 28 个脚本**（每个一句话见 REPO.md 第二节）；',
     '- `tools/util/` 只留在用的脚本，**每个都必须在 REPO.md 第二节有一句话说明**'
     '（数量不硬写，读目录即知）；'),
]
for p in ['docs/REPO.md', 'AGENTS.md']:
    s = io.open(p, encoding='utf-8').read()
    for a, b in REPL:
        s = s.replace(a, b)
    io.open(p, 'w', encoding='utf-8').write(s)
    print('%s 已去硬编码' % p)

# 一次性同步脚本归档
if os.path.exists('tools/util/sync_counts.py'):
    shutil.move('tools/util/sync_counts.py', 'tools/scratch/sync_counts.py')
    print('sync_counts.py → tools/scratch/')

n = len([f for f in os.listdir('tools/util') if f.endswith('.py')])
print('tools/util 现在实际 %d 个' % n)
