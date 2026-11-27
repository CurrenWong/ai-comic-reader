# -*- coding: utf-8 -*-
"""把交付物复制到 Y: 对应的实际位置（UNC \\192.168.31.36\Data\copawdata），
   并尝试修复失效的 Y: 映射。"""
import io
import os
import shutil
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
UNC = r'\\192.168.31.36\Data\copawdata'
SRC_DIR = os.path.join(ROOT, 'data', 'tmp', 'interp5c')
os.makedirs(UNC, exist_ok=True)
print('目标目录：%s' % UNC)

items = [(os.path.join(SRC_DIR, '五页解读_口径A全套.zip'),
          '五页解读_口径A全套.zip（13文件全套：5张v2框版+5张p与h对照+p957近景+报告PNG与MD）')]
for f in sorted(os.listdir(SRC_DIR)):
    p = os.path.join(SRC_DIR, f)
    if os.path.isfile(p) and (f.endswith('_解读框版v2.jpg') or f.endswith('_p与h对照.jpg')
                              or f == 'p0957_下半_放大.jpg'):
        items.append((p, f))
items += [(os.path.join(ROOT, 'docs', 'png', '五页解读流程测试_完整重跑.png'),
           '五页解读流程测试_完整重跑.png（解读报告）'),
          (os.path.join(ROOT, 'docs', 'png', '解读流水线.png'),
           '解读流水线.png（流水线正式版文档）'),
          (os.path.join(ROOT, 'docs', '解读流水线.md'), '解读流水线.md（可编辑源文档）')]

lines = ['# 交付物（2026-11-27）', '',
         '外发媒体配额被封禁，图片发不出去，所以放在这里（Y:\\copawdata），请自行取用。', '',
         '## 关键结论（先看这段）', '',
         '- **p718 h9/p6**：h9 = `0718_9_1`→`0718_9_5`，集成判定明王 0.20（明王门限 1.495）→ 未认出；',
         '  p6 框内只有 h9，所以 p6 = **未认出(头未过门限，最像明王 0.20)**。',
         '  图上曾出现的"老君"是旧口径遗留对照字样，**已删除**（口径 A：身份只信头框，裁图判定只作参考）。',
         '- **交付 zip 已精简**：只含 5 张 v2 双图层框版 + 5 张 p↔h 对照 + p957 近景 + 报告（13 文件）；',
         '  单层老框版与旧 zip 不再打包（旧件在仓库 `_stale_preA/`、`_superseded/`）。',
         '- **流水线已固化**：`tools/interp/`（14 脚本 + `run_all.py`），',
         '  `python tools/interp/run_all.py --from 2` 离线可全量复现；文档见 `解读流水线.png/md`。',
         '- **去重逻辑按用户指示未改**：7 条 `dup_of` 仍"保留登记更早者"，备选方案记在文档「未决事项」。', '',
         '## 文件清单', '']
n = 0
for src, desc in items:
    if not os.path.exists(src):
        lines.append('- `%s` —— **缺失**' % desc)
        continue
    d = os.path.join(UNC, os.path.basename(src))
    shutil.copy2(src, d)
    n += 1
    lines.append('- `%s`（%.2f MB）—— %s' % (os.path.basename(src),
                                        os.path.getsize(d) / 1048576, desc))
io.open(os.path.join(UNC, '_清单.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('已复制 %d 个文件' % n)

# 尝试修复 Y: 映射
r = subprocess.run(['net', 'use', 'Y:', '/delete'], capture_output=True, text=True,
                   encoding='gbk', errors='replace')
print('解除旧映射:', (r.stdout or r.stderr).strip().splitlines()[-1:] if (r.stdout or r.stderr) else '')
r2 = subprocess.run(['net', 'use', 'Y:', r'\\192.168.31.36\Data'], capture_output=True, text=True,
                    encoding='gbk', errors='replace')
print('重新映射:', (r2.stdout or r2.stderr).strip())
print('\n目标目录内容：')
for f in sorted(os.listdir(UNC)):
    fp = os.path.join(UNC, f)
    if os.path.isfile(fp):
        print('  %-44s %8.2f MB' % (f, os.path.getsize(fp) / 1048576))
