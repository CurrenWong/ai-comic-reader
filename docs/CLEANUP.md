# 整理记录 2026-11-25

一次仓库整理：**只移动，不删除**。所有移走的东西都在 `_trash/2026-11-25/`（按原因分桶），
确认无误后可整体删除；代码类归档进 `tools/scratch/`（仓库既定的历史归档位）。
移动清单（机器可读）在 `data/tmp/cleanup_manifest.json`。

移动工具（均已归档到 `tools/scratch/`）：`cleanup_repo.py`（`--dry` 可预演，第一批）、`trash_big_three.py`（第二批：.venv-cv/models/plan，含依赖检查）、
安全检查 `cleanup_precheck.py`（确认没有在用的脚本 import 了被移走的模块）、
事后核对 `post_cleanup_check.py`。

---

## 一、为什么整理

清完之后的实际情况是：`chars/` 底下十几万像素的过期拼图与聚类产物混着交付图；
`tools/util/` 里有 **86 个**脚本，其中大部分是过去几轮一次性分析（结论早已写进
`FINDINGS.md`）；`docs/REPO.md` 停留在「已处理 300/1028 页、`chars/heads/` 有 3808 张、
`tools/util` 只剩 8 个脚本」的旧状态，与实况严重不符。**目标**：
留下在用的，归档有历史价值的，清掉纯过期产物，并让留下的每一个都有文档说明。

---

## 二、移入 `_trash/2026-11-25/`（120.4 MB / 602 个文件）

| 分桶 | 大小 | 内容 | 为什么 |
|---|---|---|---|
| `chars_expired/` | 104.1 MB / 536 | `头图聚类/`、`未知池排序/`、`未知角色候选/`、`名字线索/`、`角色卡/`、`流程抽查/`、`直给区抽查/`、`红框复核/`、`流程图/`、`img/`、`png/`、`头图SigLIP聚类.md+png`、`头图分族统计.md+png`、`老者_候选_*.jpg`（12 张）、`明王_检索对照.jpg`、`明王_两路检索对照.jpg` | 真值表路线之前的轮次产物，结论已在 `FINDINGS.md`；老者试跑图已由 `add_character.py` 现出 |
| `data_tmp/` | 15.1 MB / 48 | `v2_*`、`v4_*`、`split_sweep*`、`modes.json`、`feat_*`、`logits_eva02_tagger.npy`、`emb_siglipB_variants.npz`、`emb_tta_siglip*`、`emb_sigliplarge384*`、`workload*`、`待人眼队列.csv`、`ref_crops/` 等 | 使用它们的脚本已归档进 `scratch`；**保留**的是现流程要用的 `emb_*`／`emb_extra_*`／`tag_prob_r224.npy`／`panel_emb_siglip.*`／`heads_full.jsonl`／`name_locations*.json`／`prototypes.json`／`pred_*.npy`／`selected_tags.csv` |
| `probe_samples/` | 1.0 MB / 12 | `probe/sample_*.jpg` | 第一轮版面/OCR 勘察样图 |
| `data_superseded/` | 0.2 MB / 4 | `truth_v2/v3/v4.json`、`truth_final.json.bak_明王前` | 唯权威已是 `truth_final.json`；备份已在 git 历史里 |
| `root_junk/` | — | `0.04`（内容只有 "ok"）、`_5.log` 等日志 | 误产生/临时文件 |

**明确保留**（不是过期）：`chars/真值表.md`、`chars/真值表.png`、`chars/真值表验证.png`
（FINDINGS 引用的历史证据）、`chars/新角色/` 里明王的 6 张（确认图、入表图、台词页组）、
`chars/refs/`、`chars/temp/heads_v4/`。

---

## 三、移入 `tools/scratch/`（代码归档，共 72 个）

- **68 个 `tools/util/*.py`** → `tools/scratch/`：过去的聚类/分族/校准/原型/候选排序/
  编码器评测等一次性分析（`cluster_*.py`、`build_v*_*.py`、`test_*.py`、`eval_*`、
  `seed_expand_*`、`priority_*`、`supervised_attr.py`、`rule_labeler.py`、`space_calibration.py` …）。
  它们的结论都在 `docs/FINDINGS.md`，代码留档备查。
- **4 个 `probe/*.py`** → `tools/scratch/probe/`。

`tools/util` 因此从 **86 → 22 个**（全部在 `REPO.md` 第二节有一句话说明）；
`tools/scratch` 现有 264 个脚本，定位不变：**历史归档，不要在新流程里引用**。

**保留标准**（留在 `tools/util` 的）：当前流程直接要用 — 真值表渲染与体检、嵌入补算、
三模型验证、找名字、新角色检索与扩样、交付渲染（md/html→PNG）、环境打桩、本轮整理工具。

---

## 四、没有动的东西（以及为什么）

| 项 | 大小 | 判断 |
|---|---|---|
| `.venv-cv/` | 189.3 MB | 本地虚拟环境（cv2 等），**不是仓库内容**、未跟踪。**2026-11-25 用户确认后已移入 `_trash/2026-11-25/local_env/.venv-cv/`**。⚠️ venv 里写死了绝对路径 —— **移回原路径即可恢复**，想用只能移回，别在原地重建同名目录后混用 |
| `src/` | 64.9 MB | 原书 `book.epub` + 人物关系图，**输入素材** → 留 |
| `models/` | 48.3 MB | 人头检测器（yunet/yolov8n-face/head_v20s/lbpcascade）。当前切头走 VLM，**在用脚本一个都不引用**（只有已归档的 scratch 脚本引用）→ **2026-11-25 用户确认后已移入 `_trash/2026-11-25/models/`** |
| `plan/` | 6.5 MB | 最初的 16 页方案（`plan.html` + 16 张长图 + `AI漫画解读方案_16页.zip`，历史交付物）→ **2026-11-25 用户确认后已移入 `_trash/2026-11-25/plan/`**（zip 是已交付过的成品，要留存就别清理 `_trash`） |
| `chapters/` | 0.2 MB | 最终成品 → 留 |
| `data/anchors.jsonl` | — | 里面有**手写**的几行，重跑会丢 → 留（AGENTS.md 明令别动） |

### 第二批移出（2026-11-25 当天追加，244.1 MB / 2566 文件）

`.venv-cv`（189.3 MB）→ `local_env/`、`models`（48.3 MB）、`plan`（6.5 MB）。
移出前做了**依赖检查**：`tools/util`、`tools/pipeline` 的在用脚本对这些路径**零引用**
（唯一命中是检查脚本自己的排除名单）。清单已追加进 `data/tmp/cleanup_manifest.json`。

---

## 五、文档同步（"有用的部分都有对应文档说明"）

- `docs/REPO.md` **整体重写**：目录职责表、`tools/util` 22 个脚本逐条说明、
  `chars/`/`data/` 内容、**加新角色的 SOP**、已知坑清单。
- 本文 `docs/CLEANUP.md` 新增：移走了什么、移到哪、为什么、什么没动。
- `AGENTS.md`：`md2png` 示例路径改为现存路径；补「改完真值表必须重渲染 + 跑
  `final_checkup.py`」「读真值表的脚本别硬编码人物列表」。
- `tools/scratch/README.md`：追加本轮归档批次与原因。
- 机器可读清单：`data/tmp/cleanup_manifest.json`（每条 `src → dst + why`）。

---

## 六、回滚方式

```bash
# 单件恢复
move "_trash\2026-11-25\chars_expired\头图聚类" "chars\头图聚类"
# 代码从 git 取
git log --oneline -- tools/scratch/cluster_heads.py     # 找到删除前的提交
git checkout <commit>^ -- tools/scratch/cluster_heads.py
```

`_trash/` 已 gitignore，不会被提交；确认一个月内没人喊要，直接删目录即可。
