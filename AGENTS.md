# 工作区

这是 AI 漫画解读项目。先读这几份：

- `docs/REPO.md` —— 目录结构、数据在哪、哪些别动、**加新角色的 SOP**
- `docs/PIPELINE.md` —— 主线 20 步，每步输入输出与成本
- `docs/解读流水线.md` —— **视觉解读流水线（正式版）**：入口、七层、身份口径 A、脚本清单、验收数字
- `docs/FINDINGS.md` —— 踩过的坑（**动手前必读**）
- `docs/CLEANUP.md` —— 整理记录：什么被移走、移到哪、怎么回滚

## 解读流水线（正式，2026-11-27 固化）

- **入口只有一条**：`python tools/interp/run_all.py`（`--from 2` = 跳过 VLM 的第 1 步，离线重出交付物）。
  细节全在 `docs/解读流水线.md`；本节只写**不许违反的硬规矩**。
- 脚本一律进 `tools/interp/`（解读流水线），不要再往 `tools/scratch/` 丢正式流程。
- **身份口径 A（用户定稿）**：身份**只信头框 h**（精确切头 + 类锚点集成）；头没过门限但
  `z ≥ 0.95×门限` → 标「疑似（擦线）」；其余一律「未认出」。
  **人物框 p 的裁图判定只是参考**（`crop_char`），**不许当结论、不许画成身份**。
- **头框页面坐标只信模板匹配**（`locate_heads_tm.py`，1/3 缩放 matchTemplate，sim ≥0.90）：
  禁用「面板比例反推」——实测会把 `0957_6_2` 算成宽 595（溢出页面 >1000）。
- **补切头只进头图库、不进真值表**；**去重跨记录全页比对**（同页 IoU ≥0.5 → 新条标 `dup_of`，
  保留登记更早者，不删文件）。**7 条 `dup_of` 的保留策略用户尚未确认，不许擅自改。**
- 图上**必须**写清身份来源（`(头框)`/`(擦线)`/`(未认出)`/`(框内无头)`），头框标签要直接印归属
  （`h3 清凝 →p7`）；**不许把"没显示"当成"认不出"**（用户为此两次误读）。
- 旧口径产物在 `data/tmp/interp5c/_stale_preA/`（**只查阅、不交付**），被取代的中间 zip 在
  `_superseded/`。改动真值表/头图库前先备份（脚本已自动备份，别删那些 `.bak_*`）。

## 约定

- **主线只有一条**：`tools/pipeline/stepNN_*.py`，编号即顺序，`run_all.py` 串起来。
- **新脚本一律进 `tools/pipeline/`（主线步骤）、`tools/util/`（看数据/出图/出报告）
  或 `tools/interp/`（视觉解读流水线）。**
- `tools/scratch/` 是归档，不再维护，新流程不要引用。
- 脚本命名 `stepNN_动词.py`；报告/可视化用 `xx_report.py`。
- 所有路径从 `ROOT` 推，不写绝对路径；`ROOT` 已经是三层 `dirname`。
- 每个脚本顶部统一引导：

```python
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
```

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

## 切头与判身份的正确定义 —— 别再用 VLM 直切、别用质心/簇心

### A. 切头：`tools/pipeline/step06_heads.py`（= 原 `tools/util/heads_yolo_verify.py`，现为薄封装）

1. 格来源 = `data/panels.jsonl`（**不是** pages.vlm.jsonl，两套格划分不同源）
2. 格图 **×3 LANCZOS** 放大
3. **YOLO 专用头检测模型** `models/head_v20s_model.onnx`（onnxruntime，letterbox 640，大图 640
   窗口 tiled 检测 + NMS，conf=0.25）——**这是检测器，不是 VLM**
4. 规则过滤：边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
5. **单候选且 score ≥0.5 → 跳过 VLM**（单候选免校验）
6. 多候选 → VLM 看【图1 整格 + 图2 候选编号网格图】，剔除非头 + 写外貌描述；
   **VLM 没提到的候选直接丢弃**
7. 输出去 `--heads-dir`（权威库 `chars/temp/heads_v4/`，3414 张）+ `--out`（权威记录
   `data/tmp/heads_full.jsonl`）。文件名 `{页:04d}_{格}_{i}.jpg`，**无 p 前缀**
8. **权威记录 = `data/heads_v4.jsonl`（已入库，4274 格 / 3387 头 / 带 chapter）**；
   读头记录一律 `from heads_source import resolve`（`tools/pipeline/heads_source.py`），
   别硬写 `data/heads.jsonl` —— 那份旧记录引用的 `chars/heads/` 已进 `_trash`，**0% 文件存在**

⚠️ **禁止**用 VLM 直接在格图/整页上切头：5 页实测 VLM 直切 81~97 框 vs 正确 33~35 头，
框位漂、混入气泡。`data/heads.jsonl`（298 页那份）是旧版 VLM 直切残留，别当权威。
`models/head_v20s_model.onnx` **必须保留**（切头内核，2026-11-26 从 _trash 恢复）。

### B. 判身份：`tools/pipeline/step06b_head_identity.py`

- 统计量 = **该类锚点 top3 余弦均值**（SigLIP；查询若属于该类则剔除自身）
- 门限 = **原始相似度 τ=0.90** → 229 条严格留一：判对 89.5% / 精度 97.1% / 串角色 2.6%
  （τ=0.93 → 精度 99.4% / 召回 67.2%）
- 簇只在已知侧不过关时**兜底**；**禁用质心或簇心去竞争**（质心 τ=0.88 召回只有 50%，
  且会把已知角色吸进簇里 —— 这就是用户看到的"已知角色被分进簇"的真因）
- 别再用 μ/σ 标准化 + z 门限：等价原始相似度 ≈0.948，召回只剩 38%
- **自检纪律**：报任何覆盖/准确率数字前，必须严格留一（曾把查询自己算进 top-3 得到虚高
  92%，属自比渗漏，已撤回）

复现（不覆盖正式目录）：
`python tools/pipeline/step06_heads.py --pages 48,236,718,875,957 --workers 4 --heads-dir chars/temp/pilot_heads --out data/tmp/pilot_heads.jsonl`
`python tools/pipeline/step06b_head_identity.py --heads <上面的 out> --emb data/tmp/test_emb --out data/tmp/test_identity.jsonl`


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

## 数据

- 人工确认过的名字只写 `data/user_names.json`，不要改 `head_names.json`（那是机器推断）。
- `panels.jsonl` 是主记录，但凡是 `step04` 之后新增的字段，重跑 `step04` 会被清空。
- 生成物（`pages/`、`chars/`、`chapters/`、`ocr.jsonl` 等）不进 git。

## 别动

- `data/user_names.json`（人工结论，没有备份就没了）
- `src/`（原书 `book.epub`）、`pages/`（原始素材）
- `data/anchors.jsonl` 里手写的那几行

## 交付偏好：报告发 PNG，不发 md（2026-11-23 用户要求）

**凡是给用户看的报告，一律渲染成 PNG 再发，不要直接发 .md 文件。**

**如果 `send_file_to_user` 报 `Outbound media storage quota exceeded`**（外发媒体配额是服务端
累计计数，本地清磁盘无效），改用 workspace skill **`send-files-tmpfile`**（tmpfile.link 临时链接，
匿名上传 7 天过期）：压缩包该站拒收 → 逐文件上传或打多页 PDF；再不行就落到本地目录
（如 `Y:\copawdata` = `\\192.168.31.36\Data\copawdata`）并把绝对路径给用户。上传前先判断内容
敏感性——匿名链接是公开的。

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

### C. 切头/匹配的三个已知缺口（2026-11-26 实测）

- **格划分不覆盖页底**：全库格面积中位仅占页面 61%、格最低边界 y 中位 708 → 页底约三成无格，
  那里的头**永远切不到**。补切流程：未覆盖带裁条 → ×3 → YOLO → 登记时**必须带 `bbox_page`**
  （页归一化 [x,y,w,h]），否则下游对不回页面坐标。
- **侧脸/低头 检测器漏检**（conf 降到 0.05 也不出候选）：代偿用 C 层人物框**上部 45%** 裁切
  （`src=person_top_fallback`），**只进头图库、不进真值表**，身份需用户确认后才能当锚点。
- **人物框 ↔ 头框 的匹配判据**：**禁用"中心距 ≤90"**——人框中心偏下、头在框上部，
  p957 的 p10 差 98.7 就被漏掉。正确判据 = **头中心落在人框内即匹配**，
  多个候选取靠近"人框上部中心"者；都不在框内才退回最近中心 ≤90。
  效果：五页解读 D2 匹配 25→31 人、拿到身份 10→16。
- **展示纪律（2026-11-27 按口径 A 改写）**：框版上人物框的身份**只有一个来源——头框**，
  并标出来源（`(头框)`／`(擦线)`／`(未认出)`／`(框内无头)`）+ 它依据的头框（`←h3`）；
  头框标签要**直接印归属 p#**（`h3 清凝 →p7`），不许让人靠空间关系猜
  （p875 的 h3 框右边缘越过 p8 左边缘 13 单位，就被用户误读成 p8 的）。
  **裁图判定不再画成身份**（口径 A 降级为参考）——旧写法「同时画头框路径与裁图路径并标来源」
  **已废弃**，因为用户已明确"p 的判断不如 h 准"。
