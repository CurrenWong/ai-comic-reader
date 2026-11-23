# -*- coding: utf-8 -*-
"""渲染真值表并更新 AGENTS.md / docs/REPO.md 说明清理后的结构。"""
import io
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')

# 渲染
for s in ['tools/util/render_truth_md.py', 'tools/util/render_truth_final.py']:
    r = subprocess.run(['python', s], capture_output=True, text=True)
    print('%s → %s' % (s, r.stdout.strip() or r.stderr.strip()[:120]))

AG = 'AGENTS.md'
s = io.open(AG, encoding='utf-8').read()
add = """## 目录与产物（2026-11-23 清理后）

- **头图唯一位于 `chars/temp/heads_v4/`**（命名 `PAGE_PANEL_HEAD.jpg`）。
  旧的 `chars/heads/`、`heads_v2/v3/new/pB`、`chars/gallery/`、`chars/temp/thumbs|sheets`
  已全部移入 `_trash/`（未跟踪目录，确认无误后再删）。
- `chars/` 现在只剩：`真值表.md`、`真值表.png`（当前真值表的可读版与配图）、
  `refs/`（参考图）、`temp/heads_v4/`（头图）、`img/`。
- `data/tmp/` 只保留：`heads_full.jsonl`（每张头图的描述/页码）、
  `emb_*.npy/.json`（三个模型的嵌入）、`emb_extra_*.npy/.json`（非 heads_v4 样本的补算嵌入）。
  其余中间产物已清理。
- `tools/util/` 只留当前在用的 8 个脚本（见 REPO.md）；其余 167 个旧流程脚本已删
  （git 历史可取回）。一次性脚本一律进 `tools/scratch/`。

"""
if '目录与产物（2026-11-23 清理后）' not in s:
    s = s.replace('## 唯一真值表', add + '## 唯一真值表')
    io.open(AG, 'w', encoding='utf-8').write(s)
    print('AGENTS.md 已更新')

RP = 'docs/REPO.md'
s = io.open(RP, encoding='utf-8').read()
CUR = ['make_truth_final.py', 'render_truth_md.py', 'render_truth_final.py',
       'verify_siglip.py', 'embed_extra.py', 'four_people_img.py', 'emb_report.py',
       'stub_torchaudio.py']
NEW_SEC = """### `tools/util/` — 当前在用的脚本（2026-11-23 精简后只剩这些）

| 脚本 | 作用 |
|---|---|
| `make_truth_final.py` | 写唯一真值表 `data/truth_final.json` |
| `render_truth_md.py` | 真值表 → `chars/真值表.md` |
| `render_truth_final.py` | 真值表 → `chars/真值表.png`（一人一段 + 页码） |
| `verify_siglip.py` | 四人锚点上跑 CLIP/DINOv2/SigLIP 留一 1-NN，出混淆矩阵 |
| `embed_extra.py` | 给不在 heads_v4 的样本补算三个模型的嵌入 |
| `four_people_img.py` | 四人横排对照大图 |
| `emb_report.py` | 嵌入模型评估报告（读真值表） |
| `stub_torchaudio.py` | 环境里 torchaudio 坏了的打桩模块 |

> 旧流程的 167 个脚本（命名/聚类/核对台那套）已删除，需要时从 git 历史取回。
"""
i = s.find('### `tools/util/` — 工具')
if i >= 0:
    j = s.find('### `tools/scratch/`', i)
    s = s[:i] + NEW_SEC + '\n' + (s[j:] if j > 0 else '')
    io.open(RP, 'w', encoding='utf-8').write(s)
    print('REPO.md 已更新')
else:
    print('REPO.md 未找到 tools/util 小节，跳过')
