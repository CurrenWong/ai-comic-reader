# 工作区

这是 AI 漫画解读项目。先读这几份：

- `docs/REPO.md` —— 目录结构、数据在哪、哪些别动
- `docs/PIPELINE.md` —— 主线 20 步，每步输入输出与成本
- `docs/FINDINGS.md` —— 踩过的坑（**动手前必读**）

## 约定

- **主线只有一条**：`tools/pipeline/stepNN_*.py`，编号即顺序，`run_all.py` 串起来。
- 新脚本一律进 `tools/pipeline/`（主线步骤）或 `tools/util/`（看数据/出图/出报告）。
- `tools/scratch/` 是归档，不再维护，新流程不要引用。
- 脚本命名 `stepNN_动词.py`；报告/可视化用 `xx_report.py`。
- 所有路径从 `ROOT` 推，不写绝对路径；`ROOT` 已经是三层 `dirname`。
- 每个脚本顶部统一引导：

```python
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
```

## 目录与产物（2026-11-23 清理后）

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

## 唯一真值表

- **`data/truth_final.json` 是唯一权威真值表**（2026-11-23 用户确认，34 条：
  清凝10 / 老君10 / 玄离10 / 无限4）。
- 旧的 K 簇真值表、v2/v3 候选表**一律作废**，已挪进 `data/_superseded/`，不要引用。
- 生成脚本：`tools/util/make_truth_final.py`；可读版：`chars/真值表.md`。
- 参考图（用户上传的无限样张）：`data/refs/wuxian_L1..L4.jpg`。

## 数据

- 人工确认过的名字只写 `data/user_names.json`，不要改 `head_names.json`（那是机器推断）。
- `panels.jsonl` 是主记录，但凡是 `step04` 之后新增的字段，重跑 `step04` 会被清空。
- 生成物（`pages/`、`chars/`、`chapters/`、`ocr.jsonl` 等）不进 git。

## 别动

- `data/user_names.json`（人工结论，没有备份就没了）
- `epub/`、`pages/`（原始素材）
- `data/anchors.jsonl` 里手写的那几行
