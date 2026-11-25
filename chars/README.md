# chars/ 说明（2026-11-25 重写）

这个目录放**与"人"有关的图像产物**。所有图片都是生成物（除个别交付图外不进 git），
可由 `pages/` + `data/` + `tools/` 重新生成。目录职责与脚本地图见 `../docs/REPO.md`。

## 一、现在只剩 7 项

| 项 | 是什么 | 怎么来的 | 能不能删 |
|---|---|---|---|
| `temp/heads_v4/` | **头图唯一位置**（3414 张，命名 `PAGE_PANEL_HEAD.jpg`） | `tools/pipeline/step06_heads.py --heads-dir chars/temp/heads_v4` | 不能（全库身份工作都基于它） |
| `真值表.png` | 真值表配图（一人一段，含页码） | `python tools/util/render_truth_final.py` | 能（可重生成），但它是**交付物**、强制入库 |
| `真值表.md` | 真值表可读版 | `python tools/util/render_truth_md.py` | 能（可重生成） |
| `真值表验证.png` | 48 锚点轮的模型验证图（历史证据，`docs/FINDINGS.md` 引用） | `tools/scratch/verify_models.py`（已归档） | 建议留 |
| `新角色/` | 新角色的检索候选、确认图、入表图（如 `明王_*`） | `add_character.py` / `ref_search.py` / 人工拼图 | 确认交付后可按需清 |
| `refs/` | 35 张手工挑的人物参考图（`abo.jpg`、`axian.jpg`…） | 人工 / 早期 `auto_seed` | 建议留（种子比对用） |
| `README.md` | 本文件 | — | — |

## 二、已移走的（`_trash/2026-11-25/chars_expired/`，104 MB）

2026-11-25 整理时移出：`头图聚类/`（436 项）、`未知池排序/`、`未知角色候选/`、`名字线索/`、
`角色卡/`、`流程抽查/`、`直给区抽查/`、`红框复核/`、`流程图/`、`img/`、`png/`、
`头图SigLIP聚类.md+png`、`头图分族统计.md+png`、`新角色/老者*`（12 张，试跑产物）、
`新角色/明王_检索对照.jpg`、`明王_两路检索对照.jpg`（中间对照图）。

其中有些**可以重跑重建**，不要从 `_trash` 里翻：
- `名字线索/` → `python tools/util/name_clues.py`
- `npc/候选` 类拼图 → `python tools/util/add_character.py --name X --files …`
- 报告 PNG → `python tools/util/md2png.py`

清单与理由见 `../docs/CLEANUP.md`，机器可读版 `../data/tmp/cleanup_manifest.json`。

更早的一批（`heads/`、`heads_v2/v3/new/pB`、`gallery/`、`temp/thumbs|sheets`）在 2026-11-23
就进过 `_trash`；`temp/` 现在只保留 `heads_v4/`。

## 三、⚠️ 头图裁框带黑边（重要，仍然有效）

`heads_v4/` 里的人头裁图**普遍带黑边**（旧统计：平均 37% 纯黑，2103 张 >30%），
根因是模型返回像素坐标而代码按 0–1000 归一化处理，导致裁框越界。
详见 `../docs/FINDINGS.md`「坐标越界」一节。

**影响**：人眼看不受影响；但模型比对时有效像素少，是「同一人被拆成多簇」的原因之一。
**注意**：这个坑在 `step06_heads` 的新口径下是否已修，需要在补跑时先核对
（已知 `p1026` 等页没有头图，补跑前先看这一节）。

## 四、常用命令

```bash
# 真值表 → 可读版 / 配图 / 交付图
python tools/util/render_truth_md.py
python tools/util/render_truth_final.py
python tools/util/make_truth_delivery.py      # 压到 ~780 KB 的 JPEG 交付图

# 改完真值表体检
python tools/util/final_checkup.py

# 报告 → PNG（交付偏好：发 PNG 不发 md）
python tools/util/md2png.py docs/FINDINGS.md

# 找下一个角色 / 出候选
python tools/util/name_clues.py
python tools/util/add_character.py --name 老者 --files 0504_4_2.jpg,0590_2_1.jpg
```
