# -*- coding: utf-8 -*-
"""把 AI_comic_reader 的 canonical 路径写进 MEMORY.md（热层，一行一项）。"""
import io
import os
import re

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()

BLOCK = """
## AI漫画解读（D:\\Project\\AI_comic_reader）

- **唯一真值表 = `data/truth_final.json`**（48 条：清凝10 / 老君10 / 无限18 / 玄离10）。
  旧的 K 簇表 / v2 / v3 一律作废，在 `data/_superseded/`。
- **唯一头图目录 = `chars/temp/heads_v4/`**（命名 `PAGE_PANEL_HEAD.jpg`）。
  `chars/heads`、`gallery`、`thumbs`、`sheets`、`heads_v2/v3/new/pB` 已移入 `_trash/`
  （未跟踪，确认后 `rmdir /s /q _trash` 即可，246 MB）。
- 交付物：`chars/真值表.md`、`chars/真值表.png`；参考图 `data/refs/wuxian_L*.jpg`。
- `tools/util/` 只剩 8 个当前脚本；167 个旧流程脚本已删（git 历史可取回）。
- **红线**：`verify_siglip.py` 曾覆盖式改写真值表 —— 改脚本时别让它写回。
- **老君 ↔ 无限 只能人眼认**：文本描述逐字相同（都深蓝发+蓝瞳+额饰），
  CLIP 同角色检索时老君相似度(0.908)还高于无限(0.903)。唯一区分是
  白额带/白纹/银饰→无限、黑带→老君，但 VLM 描述几乎不提（全库仅 43 张提白带）。
- 嵌入模型成绩（48 锚点留一 1-NN）：SigLIP 79.2% > CLIP 70.8% > DINOv2 56.2%；
  错分几乎全在老君↔无限。瓶颈是标签质量不是模型。
- **本机模型当前无法看图**（多模态被剥离），涉及图像的判断要交给用户。
"""

if 'AI漫画解读（D:\\Project\\AI_comic_reader）' not in s:
    s = s.rstrip() + '\n' + BLOCK
    io.open(P, 'w', encoding='utf-8').write(s)
    print('MEMORY.md 已追加项目段，长度 %d → %d' % (len(s) - len(BLOCK), len(s)))
else:
    # 已存在则替换该段
    i = s.index('## AI漫画解读（D:\\Project\\AI_comic_reader）')
    s = s[:i].rstrip() + '\n' + BLOCK
    io.open(P, 'w', encoding='utf-8').write(s)
    print('MEMORY.md 已更新项目段')

# 报一下是否超预算
line = len(s.splitlines())
print('行数 %d / 200，%d KB / 20 KB'
      % (line, len(s.encode('utf-8')) / 1024))
