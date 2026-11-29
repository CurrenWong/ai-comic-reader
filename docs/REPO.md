# 仓库结构说明（2026-11-25 重写）

项目：**用大模型读懂漫画**。样本《蓝溪镇》（4 卷 / 102 章 / 1028 页 EPUB）。
根目录：`D:\Project\AI_comic_reader`

一句话流程：
`EPUB → 页面归一化 → OCR → 视觉结构化 → 气泡挂格 → 切头 → 人物归类（真值表） → 逐页要点 → 章摘要`

---

## 零、先读哪几份（导航）

| 文件 | 内容 |
|---|---|
| [`../AGENTS.md`](../AGENTS.md) | **硬规矩**：目录约定、已知坑、身份判定优先级、跑批算账、收尾清单 |
| `REPO.md`（本文） | 目录职责与脚本地图：什么在哪儿、谁是"在用"、谁已归档 |
| [`FINDINGS.md`](FINDINGS.md) | 所有实验的结论与教训（含失败路线，别重复踩） |
| [`PIPELINE.md`](PIPELINE.md) | 主线 20 步的输入输出与依赖顺序 |
| [`解读流水线.md`](解读流水线.md) | **视觉解读流水线（正式版）**：七层、身份口径 A、脚本清单、验收数字、未决事项 |
| [`角色标注流程.md`](角色标注流程.md) | 人工确认角色头图的作业流程 |
| `CLEANUP.md` | 整理记录：哪些东西被移走、移到哪、为什么（可恢复） |
| `data/truth_final.json` | **唯一权威真值表**（角色→头图） |
| `data/characters.json` | 人物卡：角色/别名/台词频次/相关头图/标注状态 |

---

## 一、目录职责

| 目录 | 放什么 | 作用 | 入库 |
|---|---|---|---|
| `src/` | `book.epub`（原书）、人物关系图 | 输入素材，**只读不改** | ❌ |
| `pages/` | `v{1-4}/ch{NN}-{章节名}/p{NNNN}.jpg`（1028 张） | 拆包后按卷/章/页重排的页面图 | ❌ |
| `chapters/` | `v{卷}-{章}.md`（35 份）、概览 | **最终成品**：人可读的逐章速读 | ✅ |
| `tools/pipeline/` | `step01…step20` + `run_all.py` + `vlm.py` + `coords.py`（23 个） | 主干管线，编号即顺序 | ✅ |
| `tools/interp/` | **视觉解读流水线（2026-11-27 固化，14 个）**：`run_all.py` 一键跑；`run_pages` / `render_sheets` / `recalc_match` / `apply_policy` / `update_stat` / `render_report` / `render_ph_compare` / `locate_heads_tm` / `pack` / `verify_zip` / `inspect_*` | 把一页漫画读成「谁在场、谁说了哪句、他是谁」；说明见 `docs/解读流水线.md` | ✅ |
| `tools/util/` | **当前在用**脚本（逐个说明见第二节；数量以目录为准，不硬写） | 真值表 / 嵌入 / 新角色 / 命名线索 / 交付渲染 | ✅ |
| `tools/scratch/` | 264 个被取代或一次性的脚本（含 `probe/`） | **历史归档，不再维护、不要引用** | ✅ |
| `models/` | `head_v20s_model.onnx`（+labels/type/threshold）、`yolov8n-face.onnx`、`yunet.onnx`、`lbpcascade_animeface.xml` | **切头用的专用检测模型**。`head_v20s_model.onnx` 是正式管线 `step06_heads.py` 的检测内核 → **必须保留**（2026-11-26 从 `_trash` 恢复）；其余为实验备份 | ✅ |
| `plan/` | ~~`plan.html` + `png/*` + `AI漫画解读方案_16页.zip`~~ | 最初的 16 页方案（历史交付物）→ 2026-11-25 已移入 `_trash/2026-11-25/plan/`（可恢复） | ❌ |
| `chars/` | 见第三节 | 人物图像库与交付图 | 多数 ❌ |
| `data/` | 见第四节 | 数据层 | 部分 |
| `docs/` | 本文件 + FINDINGS / PIPELINE / 角色标注流程 / CLEANUP + 渲染 PNG | 文档 | ✅ |
| `_trash/` | 整理回收站（按日期分桶：`chars_expired/`、`data_tmp/`、`data_superseded/`、`probe_samples/`、`root_junk/`、`local_env/`、`models/`、`plan/`） | 移走的东西，确认无误后可整体删除 | ❌（已 gitignore） |

> `probe/` 已在 2026-11-25 整理中移入 `tools/scratch/probe/`，样图进 `_trash/2026-11-25/probe_samples/`。
> 同一批还移了：`models/`（旧检测器，48 MB）、`plan/`（立项期 16 页方案，6.5 MB）、
> `.venv-cv/`（本地虚拟环境，189 MB）→ 均在 `_trash/2026-11-25/` 下，理由见 `docs/CLEANUP.md`。

---

## 二、`tools/util/` —— 当前在用脚本（每个一句话；数量以目录为准）

### 真值表（核心，改动后必须重渲染 + 体检）
| 脚本 | 作用 |
|---|---|
| `render_truth_md.py` | 真值表 → `chars/真值表.md`（人物列表**动态**读取） |
| `render_truth_final.py` | 真值表 → `chars/真值表.png`（一人一段 + 页码，可多人跨页折行） |
| `truth_light.py` | 真值表 → 轻量交付：`chars/真值表.jpg`（整表压缩，~1.3MB）+ `chars/真值表_分角色/<角色>.png`（每人一张，列=序号/文件/页/描述/来源）+ `chars/真值表_分角色.zip` |
| `html2png.py` | HTML → PNG（Playwright 无头 Chrome，整页截图 + 200 色量化，超高自动分页并打 zip）。用法：`python tools/util/html2png.py docs/xxx.html`。用于方案图/剧情卡出图 |
| `final_checkup.py` | **改完真值表的体检**：语法、`total=Σn=Σfiles`、跨人物重复、entries 对齐、渲染、旧计数残留 |
| `make_truth_final.py` | ⚠️ 只重建「4 人种子版」，**有 `--force` 护栏**，直接跑会抹掉后来增量，不要随意执行 |

### 嵌入与验证
| 脚本 | 作用 |
|---|---|
| `embed_extra.py` | 给**不在 `heads_v4`** 的样本（如上传参考图）补算三模型嵌入（`emb_extra_*`） |
| `embed_missing.py` | 给 `heads_v4` 里缺嵌入的头图补算（按现有 json 差集） |
| `embed_eva02_all.py` | 全量重算 EVA02 标签器特征（`tag_prob_r224.npy` 的来源） |
| `verify_siglip.py` | CLIP / DINOv2 / SigLIP 留一 1-NN + 混淆矩阵（读真值表；`total` 已改动态） |
| `emb_report.py` | 嵌入模型评估报告（读真值表） |
| `four_people_img.py` | 多人横排对照大图，可传角色名（`python four_people_img.py 明王 无限`） |

### 新角色（加角色的整条流水线）
| 脚本 | 作用 |
|---|---|
| `ocr_names.py` | 从 `ocr.jsonl` 用词频/n-gram 捞人名，出词频榜（**找下一个角色的入口**） |
| `name_locations.py` | 名字 → 出现页/画格（VLM 口径） → `data/tmp/name_locations.json` |
| `name_locate_ocr.py` | 同上，OCR 精确口径 → `name_locations_ocr.json` |
| `name_clues.py` | 名字线索汇总（台词上下文、候选头图） |
| `panel_match.py <参考图>` | **参考图自检**：与全库 4274 画格做原图匹配（>0.95=漫画原格可定位；~0.88=域外 promo 图，检索不可自证） |
| `ref_search.py <参考图> [角色名]` | VLM 定位卡面头部 → 裁头 → 同预处理编码 → 全库相似度排序 |
| `add_character.py --name X --files …` | 新角色扩样：训新类 → 候选清单 + 自检（种子留一、对已入表角色的误伤率） |

### 交付、体检与环境
| 脚本 | 作用 |
|---|---|
| `md2png.py` | Markdown 报告 → 样式化 HTML → 无头浏览器整页截图 PNG（**交付偏好：发 PNG**） |
| `html2png.py` | 同上，输入直接是 HTML |
| `make_truth_delivery.py` | 真值表 → 可直接发送的 JPEG 交付图（自动压到 ~780 KB 内） |
| `smoke_test.py` | **整理/大改后的回归冒烟测试**：全脚本语法、真值表链路、关键资产、工具链 `--help`、`_trash` 未入库 |
| `doc_link_check.py` | **文档引用体检**：全仓 .md 里提到的路径是否还存在（死引用清单） |
| `sync_labeling_doc.py` | 把 `name_clues.py` 内嵌的 DOC 同步写出到 `docs/角色标注流程.md`（防两处漂移） |
| `final_checkup.py` | 改完真值表的体检（见上表） |
| `stub_torchaudio.py` | 环境里 torchaudio 损坏时的打桩模块（`transformers` 需要它才能 import） |
| `build_pages5_full_interp.py` | 五页（48/236/718/875/957）**完整解读**合成器：把 B/C/D/E 层 + `data/ocr.jsonl` + `data/truth_final.json` + `data/pages.vlm.jsonl` 合成一份逐页解读（画面叙述层 + 逐格台本 + 人物身份 + 汇总），产出 `data/tmp/interp5c/五页解读_完整版.md/.json`（全本地，不调模型） |
| `fix_pages5_bubbles.py` | 台词精校：每页 1 次 VLM，输出「气泡 → 覆盖的 OCR 行号 + 正确原文」，一次解决 OCR 乱码与行号映射（5 页共 5 次调用） |
| `fix_pages5_speakers.py` | 按气泡内各 OCR 行的说话人重算气泡说话人（混合气泡标「旁白+p1」/「多人」），不调 API |
| `make_pages5_unknown_sheet.py` | 五页**待确认头图拼图**（绿=已确认/红=未认出/黄=疑似 + 最像角色与 z 值），供人工一眼判定 |
| `png2pdf.py` | `md2png.py` 产出的分页 PNG → 合成一份 PDF（单链接交付用） |
| `heads_yolo_verify.py` | 头图检测器（`head_v20s_model.onnx`）的复核：抽检切头质量、对比不同检测器 |
| `make_repo_chart.py` | 真值表分布图（纯数据，**无版权素材**）→ `docs/img/truth_distribution.png`，供 README 展示 |
| `cleanup_repo.py` / `cleanup_precheck.py` / `post_cleanup_check.py` | 2026-11-25 整理用的移动器与安全检查（一次性，可归档；用法见 `docs/CLEANUP.md`） |

> 上表即 `tools/util/` 的**全部**在用脚本，每个都有说明；`ls tools/util/*.py` 应为上表所列（数量会随工作增删，故不在此硬写）。

---

## 三、`chars/` —— 图像库与交付图

| 路径 | 内容 | 备注 |
|---|---|---|
| `temp/heads_v4/` | **头图唯一位置**（3414 张，`PAGE_PANEL_HEAD.jpg`） | 非 `chars/heads/`；旧的已进 `_trash` |
| `refs/` | 35 张人物参考图（`abo.jpg`、`axian.jpg`…） | 不入库 |
| `新角色/` | 新角色的检索候选、确认图、入表图（`明王_*`） | 交付与留证 |
| `真值表.md` / `真值表.png` | 真值表可读版与配图（`render_truth_*.py` 生成） | PNG 强制入库 |
| `真值表验证.png` | 48 锚点轮的验证图（历史证据，FINDINGS 引用） | 保留 |
| `README.md` | chars 目录自身说明 | |

> 2026-11-25 整理：`头图聚类/`、`未知池排序/`、`未知角色候选/`、`名字线索/`、`角色卡/`、
> `流程抽查/`、`直给区抽查/`、`红框复核/`、`流程图/`、`img/`、`png/`、`头图SigLIP聚类.*`、
> `头图分族统计.*` 等 104 MB 产物已移入 `_trash/2026-11-25/chars_expired/`。

---

## 四、`data/` —— 数据层

### 4.1 权威与人工维护（**别乱动**）
| 文件 | 内容 | 谁写 |
|---|---|---|
| `truth_final.json` | **唯一真值表**（当前 5 人：清凝/老君/无限/玄离/明王）——**条数以文件内 `total`/`note` 为准，不在文档硬写** | 人工确认 + 脚本写入 |
| `characters.json` | 人物卡：角色 / **别名（狗哥=玄离）** / 台词频次 / 相关头图 / 标注状态 / 未标注候选 | 人工 |
| `user_names.json` | 人工确认的名字映射 | 人工 |
| `anchors.jsonl` | 「我叫X」姓名锚点（**里面有手写的几行，重跑会丢**） | step11 + 手工 |

### 4.2 管线产物（step01–20）
`index.json`（页索引）、`ocr.jsonl`（逐页 OCR）、`pages.vlm.jsonl`（逐页视觉结构化）、
`panels.jsonl`（**主记录**：格+气泡+人物+姓名）、
`heads_v4.jsonl`（★**权威头图记录（已入库）**：4274 格 / **3387 头** / 912 页，带 `chapter`；
头图在 `chars/temp/heads_v4/`；由 `step06_heads.py` 用专用检测模型切出。**读头记录一律走
`tools/pipeline/heads_source.py`**）、
`heads.jsonl`（⚠️ 旧版 VLM 直切残留：只 298 页，且它引用的 `chars/heads/` 已移入 `_trash`
→ **文件 0% 存在（打开就崩）**，仅在权威缺失时兜底）、
`head_identity.jsonl`（step06b：每头 → 角色/分数/簇，锚点=真值表）、
`head_names.json`、`casts2.json`、`person_graph3.json`、`clusters.json`、`clusters/`、
`rule_<名>.json`、`named_<名>.json`、`head_bbox.json`、`data/chars/`、`data/samples/`。

### 4.3 新角色检索
`char_ext/<角色>_ref.json`、`<角色>_ref2.json`、`<角色>_panel.json`（明王那轮的过程与结论）。

### 4.4 工作区与历史
| 路径 | 内容 |
|---|---|
| `data/tmp/` | 工作区（不入库）：`emb_*.npy/.json`（三模型嵌入）、`emb_extra_*`（域外样本）、`tag_prob_r224.npy`（EVA02 标签概率，70 MB）、`panel_emb_siglip.*`（4274 画格）、`heads_full.jsonl`、`name_locations*.json`、`selected_tags.csv`、`prototypes.json`、`pred_fused.npy` |
| `data/_superseded/` | 历史版本（旧真值表/旧人物表等），**只作对比，不要引用** |
| `data/refs/` | 用户上传的参考图（`wuxian_L1..L4.jpg`） |

---

## 五、怎么加一个新角色（SOP）

1. **找候选**：`ocr_names.py` 出词频榜（`data/tmp/ocr_words.json`）→ `name_locations*.json` 拿出现页；
   有参考图就先 `panel_match.py <图>` **自检**（>0.95 才说明是漫画原格）。
2. **出人眼拼图**：拼图必须**自动分页**、标题写明「第 i/N 页、第 a–b 张、共 M 张」（不许静默截断）。
3. **用户确认** → 才是真值。
4. **写入真值表**：照 `tools/scratch/add_mingwang_truth.py` 的写法——先查**与现有角色冲突**和**重复**，
   再补 `entries/n/pages/page_count`，并把 `total`/`note` 重算。
5. **补嵌入**（样本不在 `heads_v4` 时）：`embed_extra.py`。
6. **重渲染 + 体检**：`render_truth_md.py`、`render_truth_final.py`、`final_checkup.py`。
7. **扩样**：`add_character.py --name <角色> --files <种子>` 出候选清单（带自检）。
8. **记文档**：`characters.json` 状态 + `FINDINGS.md` 本轮结论与教训。

---

## 六、已知坑（详见 AGENTS.md 与 FINDINGS.md）

- `data/heads.jsonl` **只覆盖 298 页**；全量头图信息看 `heads_v4` 文件名。
- **凡读真值表的脚本，别硬编码人物列表**——加人会静默少算或把 `total` 写坏
  （已修：`make_truth_final.py`(护栏)、`verify_siglip.py`、`cluster_stats.py`、`render_*.py`、`add_character.py`）。
- **社媒/promo 风格参考图不能直接检索**：画格级原图匹配最高 ~0.88（是原格应 >0.95）。
- **名字出现的画格里的人多半不是他本人**（别人在说他）→ 名字共现不能当"找脸"的证据。
- **被强制选择的 4 分类预测不能当撞脸证据**：判断新角色与已入表角色是否撞脸，
  要先把新角色设成第 5 类再跑留一。
- `*.png/jpg` 默认不入库（例外：`chars/真值表.png`、`data/refs/*.jpg`）；`_trash/` 已 gitignore。
- `md2png.py` 输出到**同级的 `png/` 子目录**，别放在 md 旁边，避免与图表版 PNG 撞名。
- 改完真值表必须重渲染 + 跑 `final_checkup.py`。
