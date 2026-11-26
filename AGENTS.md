# 工作区

这是 AI 漫画解读项目。先读这几份：

- `docs/REPO.md` —— 目录结构、数据在哪、哪些别动、**加新角色的 SOP**
- `docs/PIPELINE.md` —— 主线 20 步，每步输入输出与成本
- `docs/FINDINGS.md` —— 踩过的坑（**动手前必读**）
- `docs/CLEANUP.md` —— 整理记录：什么被移走、移到哪、怎么回滚

## 切头（heads_v4）的正确定义 —— 别再用 VLM 直切

`chars/temp/heads_v4/` 由 **`tools/util/heads_yolo_verify.py`** 产出（提交 0da1d6f），管线是：

1. 格来源 = `data/panels.jsonl`，格图 **×3 LANCZOS** 放大
2. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640 窗口
tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
3. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
4. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
5. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
6. 输出 `chars/temp/heads_v4/{页:04d}_{格}_{i}.jpg`（**无 p 前缀**）+ 逐格记录 `data/tmp/heads_full.jsonl`

⚠️ `tools/pipeline/step06_heads.py` 写的是 `data/heads.jsonl` + `chars/heads/p####_...jpg`，
只覆盖 298 页，是**旧版残留，不是 heads_v4 的来源**。用 VLM 直接在格图/整页上切头会把框数放大
2～3 倍（5 页实测：VLM 直切 81～97 框 vs 正确 33～35 头）并混入文字框——**不要这么做**。

复现（不覆盖正式目录）：
`python tools/util/heads_yolo_verify.py --pages 48,236,718,875,957 --workers 4 --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl`
（`--outdir` / 逗号页列表为本轮新增，默认行为不变）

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

## 切头（heads_v4）的正确定义 —— 别再用 VLM 直切

`chars/temp/heads_v4/` 由 **`tools/util/heads_yolo_verify.py`** 产出（提交 0da1d6f），管线是：

1. 格来源 = `data/panels.jsonl`，格图 **×3 LANCZOS** 放大
2. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640 窗口
tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
3. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
4. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
5. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
6. 输出 `chars/temp/heads_v4/{页:04d}_{格}_{i}.jpg`（**无 p 前缀**）+ 逐格记录 `data/tmp/heads_full.jsonl`

⚠️ `tools/pipeline/step06_heads.py` 写的是 `data/heads.jsonl` + `chars/heads/p####_...jpg`，
只覆盖 298 页，是**旧版残留，不是 heads_v4 的来源**。用 VLM 直接在格图/整页上切头会把框数放大
2～3 倍（5 页实测：VLM 直切 81～97 框 vs 正确 33～35 头）并混入文字框——**不要这么做**。

复现（不覆盖正式目录）：
`python tools/util/heads_yolo_verify.py --pages 48,236,718,875,957 --workers 4 --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl`
（`--outdir` / 逗号页列表为本轮新增，默认行为不变）

## 目录与产物（2026-11-25 整理后，详见 docs/REPO.md 与 docs/CLEANUP.md）

- **头图唯一位于 `chars/temp/heads_v4/`**（命名 `PAGE_PANEL_HEAD.jpg`，3414 张）。
  旧的 `chars/heads/`、`heads_v2/v3/new/pB`、`chars/gallery/`、`chars/temp/thumbs|sheets`
  已全部移入 `_trash/`（未跟踪目录，确认无误后再删）。
- `chars/` 现在只剩 **7 项**：`真值表.md`、`真值表.png`（当前真值表的可读版与配图）、
  `真值表验证.png`（48 锚点轮的历史证据，FINDINGS 引用）、`新角色/`（新角色检索与交付图）、
  `refs/`（参考图）、`temp/heads_v4/`（头图）、`README.md`。
- `tools/util/` 只留在用的脚本，**每个都必须在 REPO.md 第二节有一句话说明**（数量不硬写，读目录即知）；
  被取代的一次性分析脚本一律进 `tools/scratch/`（264 个，只查历史，不要引用）。
- `data/tmp/` 只保留现流程要用的：`heads_full.jsonl`、`emb_*.npy/.json`、
  `emb_extra_*.npy/.json`、`tag_prob_r224.npy`、`panel_emb_siglip.*`、
  `name_locations*.json`、`prototypes.json`、`pred_*.npy`、`selected_tags.csv`。
  其使用脚本已归档的中间产物都在 `_trash/2026-11-25/data_tmp/`（含机器可读清单
  `data/tmp/cleanup_manifest.json`）。
- 整理记录与回滚方式写在 `docs/CLEANUP.md`；**下次整理照 `tools/util/cleanup_repo.py`
  的三步走**（`--dry` 预演 → `cleanup_precheck.py` 查依赖 → 移动 → `post_cleanup_check.py`）。

## 切头（heads_v4）的正确定义 —— 别再用 VLM 直切

`chars/temp/heads_v4/` 由 **`tools/util/heads_yolo_verify.py`** 产出（提交 0da1d6f），管线是：

1. 格来源 = `data/panels.jsonl`，格图 **×3 LANCZOS** 放大
2. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640 窗口
tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
3. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
4. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
5. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
6. 输出 `chars/temp/heads_v4/{页:04d}_{格}_{i}.jpg`（**无 p 前缀**）+ 逐格记录 `data/tmp/heads_full.jsonl`

⚠️ `tools/pipeline/step06_heads.py` 写的是 `data/heads.jsonl` + `chars/heads/p####_...jpg`，
只覆盖 298 页，是**旧版残留，不是 heads_v4 的来源**。用 VLM 直接在格图/整页上切头会把框数放大
2～3 倍（5 页实测：VLM 直切 81～97 框 vs 正确 33～35 头）并混入文字框——**不要这么做**。

复现（不覆盖正式目录）：
`python tools/util/heads_yolo_verify.py --pages 48,236,718,875,957 --workers 4 --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl`
（`--outdir` / 逗号页列表为本轮新增，默认行为不变）

## 唯一真值表

- **`data/truth_final.json` 是唯一权威真值表**。**条数以文件内 `total`/`note` 为准，
  不要在本文件硬写死**（2026-11-25 时的角色名单为：清凝 / 老君 / 无限 / 玄离 / 明王）。
  改了真值表必须同步重跑渲染脚本。
- **角色别名：狗哥 = 玄离**（台词里 35 次被叫狗哥、玄离 16 次）。人物卡在
  `data/characters.json`（角色 / 别名 / 台词频次 / 相关头图 / 标注状态）。
- 明王来源：用户上传社媒风格人物卡 → 卡片直检 top30 → 用户 2026-11-25 确认全对入表
  （30 张自洽 30/30，见 `data/char_ext/明王_ref.json`、`明王_ref2.json`；
  `明王_panel.json` **未生成**——画格反推那一步中途报错，结论改用 ref2 里的三项验证）。
- 旧的 K 簇真值表、v2/v3 候选表**一律作废**，已挪进 `data/_superseded/`，不要引用。
- 可读版：`chars/真值表.md`、`chars/真值表.png`；渲染脚本
  `tools/util/render_truth_md.py`、`tools/util/render_truth_final.py`（人物列表已改为
  动态读取 `truth_final.json`，加角色不必改代码）。
- 参考图（用户上传的无限样张）：`data/refs/wuxian_L1..L4.jpg`。
- ⚠️ `data/heads.jsonl` 只覆盖 298 页（旧版残留）；全量头图信息用
  `chars/temp/heads_v4/` 的**文件名**解析（`PAGE_PANEL_HEAD.jpg`）。
- 图像检索的坑：社媒/promo 风格参考图**不能**直接检索（卡面与漫画画风不一致时，
  画格级原图匹配最高只到 ~0.88，是原格应 >0.95）；参考图检索结果**必须**经用户确认
  或台词页交叉验证才能入表。
- **改完真值表必须做两件事**：① 重跑 `render_truth_md.py` + `render_truth_final.py`；
  ② 跑 `tools/util/final_checkup.py` 体检（total=Σn 一致性、跨人物重复、entries 对齐、
  渲染是否成功）。
- **读真值表的脚本一律别硬编码人物列表**：加角色时会静默少算或把 `total` 写坏。
  已知踩过坑并已修：`make_truth_final.py`（加 `--force` 护栏）、`verify_siglip.py`、
  `cluster_stats.py`（`total` 改动态求和）、`render_*.py`、`add_character.py`（改动态读取）。

## 切头（heads_v4）的正确定义 —— 别再用 VLM 直切

`chars/temp/heads_v4/` 由 **`tools/util/heads_yolo_verify.py`** 产出（提交 0da1d6f），管线是：

1. 格来源 = `data/panels.jsonl`，格图 **×3 LANCZOS** 放大
2. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640 窗口
tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
3. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
4. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
5. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
6. 输出 `chars/temp/heads_v4/{页:04d}_{格}_{i}.jpg`（**无 p 前缀**）+ 逐格记录 `data/tmp/heads_full.jsonl`

⚠️ `tools/pipeline/step06_heads.py` 写的是 `data/heads.jsonl` + `chars/heads/p####_...jpg`，
只覆盖 298 页，是**旧版残留，不是 heads_v4 的来源**。用 VLM 直接在格图/整页上切头会把框数放大
2～3 倍（5 页实测：VLM 直切 81～97 框 vs 正确 33～35 头）并混入文字框——**不要这么做**。

复现（不覆盖正式目录）：
`python tools/util/heads_yolo_verify.py --pages 48,236,718,875,957 --workers 4 --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl`
（`--outdir` / 逗号页列表为本轮新增，默认行为不变）

## 数据

- 人工确认过的名字只写 `data/user_names.json`，不要改 `head_names.json`（那是机器推断）。
- `panels.jsonl` 是主记录，但凡是 `step04` 之后新增的字段，重跑 `step04` 会被清空。
- 生成物（`pages/`、`chars/`、`chapters/`、`ocr.jsonl` 等）不进 git。

## 切头（heads_v4）的正确定义 —— 别再用 VLM 直切

`chars/temp/heads_v4/` 由 **`tools/util/heads_yolo_verify.py`** 产出（提交 0da1d6f），管线是：

1. 格来源 = `data/panels.jsonl`，格图 **×3 LANCZOS** 放大
2. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640 窗口
tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
3. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
4. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
5. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
6. 输出 `chars/temp/heads_v4/{页:04d}_{格}_{i}.jpg`（**无 p 前缀**）+ 逐格记录 `data/tmp/heads_full.jsonl`

⚠️ `tools/pipeline/step06_heads.py` 写的是 `data/heads.jsonl` + `chars/heads/p####_...jpg`，
只覆盖 298 页，是**旧版残留，不是 heads_v4 的来源**。用 VLM 直接在格图/整页上切头会把框数放大
2～3 倍（5 页实测：VLM 直切 81～97 框 vs 正确 33～35 头）并混入文字框——**不要这么做**。

复现（不覆盖正式目录）：
`python tools/util/heads_yolo_verify.py --pages 48,236,718,875,957 --workers 4 --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl`
（`--outdir` / 逗号页列表为本轮新增，默认行为不变）

## 别动

- `data/user_names.json`（人工结论，没有备份就没了）
- `src/`（原书 `book.epub`）、`pages/`（原始素材）
- `data/anchors.jsonl` 里手写的那几行

## 切头（heads_v4）的正确定义 —— 别再用 VLM 直切

`chars/temp/heads_v4/` 由 **`tools/util/heads_yolo_verify.py`** 产出（提交 0da1d6f），管线是：

1. 格来源 = `data/panels.jsonl`，格图 **×3 LANCZOS** 放大
2. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640 窗口
tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
3. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
4. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
5. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
6. 输出 `chars/temp/heads_v4/{页:04d}_{格}_{i}.jpg`（**无 p 前缀**）+ 逐格记录 `data/tmp/heads_full.jsonl`

⚠️ `tools/pipeline/step06_heads.py` 写的是 `data/heads.jsonl` + `chars/heads/p####_...jpg`，
只覆盖 298 页，是**旧版残留，不是 heads_v4 的来源**。用 VLM 直接在格图/整页上切头会把框数放大
2～3 倍（5 页实测：VLM 直切 81～97 框 vs 正确 33～35 头）并混入文字框——**不要这么做**。

复现（不覆盖正式目录）：
`python tools/util/heads_yolo_verify.py --pages 48,236,718,875,957 --workers 4 --outdir chars/temp/pilot5_yolo --out data/tmp/pilot5_heads_yolo.jsonl`
（`--outdir` / 逗号页列表为本轮新增，默认行为不变）

## 交付偏好：报告发 PNG，不发 md（2026-11-23 用户要求）

**凡是给用户看的报告，一律渲染成 PNG 再发，不要直接发 .md 文件。**

```bash
python tools/util/md2png.py --all              # 渲染仓库内全部 .md 报告
python tools/util/md2png.py docs/FINDINGS.md   # 单个文件
```

- 输出到 md 同级的 **`png/` 子目录**（例如 `docs/png/FINDINGS.png`），
  **不要**放在 md 旁边 —— 否则会和「图表版 PNG」（`chars/真值表.png`、
  `chars/真值表验证.png`）撞名。
- 用系统 Edge/Chrome（Playwright `executable_path`）整页截图，1.5 倍缩放，
  128 色量化压体积（文本文档压缩后通常 100–700 KB）。
- 超过 Chrome 截图高度上限（约 16000 px）时自动分页为 `_p1/_p2…`；
  分页截图必须同时传 `full_page=True` 和 `clip=`，否则报
  "Clipped area is either empty or outside the resulting image"。
