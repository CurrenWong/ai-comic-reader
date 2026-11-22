# 仓库结构说明

项目：**用大模型读懂漫画**。样本《蓝溪镇》（4 卷 / 102 章 / 1028 页 EPUB）。
根目录：`D:\Project\AI_comic_reader`

一句话流程：
`EPUB → 页面归一化 → OCR → 视觉结构化 → 气泡挂格 → 人物聚类/命名 → 逐页要点 → 章摘要`

---

## 一、目录职责

| 目录 | 放什么 | 作用 | 入库 |
|---|---|---|---|
| `src/` | `book.epub`（原书）、`cast_luoxiaohei.png`（人物关系图） | 输入素材，**只读不改** | ❌ 不入库 |
| `pages/` | `v{1-4}/ch{NN}-{章节名}/p{NNNN}.jpg` | S1 拆包后按「卷/章/页」重排的页面图（1028 张） | ❌ 不入库 |
| `plan/` | `plan.html`、`png/*.png`（16 张）、`render_plan.py` | 最初的方案文档（HTML + 移动端长图），记录整体设计 | html ✅ / png ❌ |
| `probe/` | `probe.py`、`probe2.py`、`ocr_pilot.py`、`ocr_speed.py` | 第一轮的可行性勘察脚本：EPUB 结构、OCR 精度与吞吐实测 | ✅ |
| `tools/` | 全部管线脚本（见下表） | 干活的地方 | ✅ |
| `tools/scratch/` | 27 个一次性脚本（`patch_*.py`、各种 `probe_*.py`） | **历史遗留**：改代码用完即弃的一次性补丁、探索脚本 | ✅ 但不再维护 |
| `tools/models/` | `lbpcascade_animeface.xml`（若下载成功） | 人脸级联，备用 | ✅ |
| `data/` | 结构化中间产物与索引 | 管线的数据层 | 部分入库 |
| `data/chars/` | `roster.json`（人物卡）、`gallery.json`（图鉴索引）、`to_name.csv`（待命名清单）、`refs_index.json` | 人物相关的**人工维护**文件 | ✅ |
| `data/samples/` | 单章样本（`pages.vlm.jsonl`、`panels.jsonl`） | 留档，便于对比回归 | ✅ |
| `data/tmp/` | 临时裁图、中间图、日志 | 每次跑的垃圾 | ❌ 不入库 |
| `data/_superseded/` | 14 个被新版本取代的中间产物（`person_graph.json/2`、`casts.json`、`persons.json` …） | 历史版本，留着是为了对比 | ✅ |
| `chars/` | `heads/`（3808 张人头裁图）、`gallery/`（图鉴参考图）、`refs/`、`*.jpg`（各类拼图与证卡） | 人物图像库 + 人工核对用的图 | ❌ 不入库 |
| `chapters/` | `v{卷}-{章节}.md`（每章摘要）、`卷一-概览.md` | **最终成品**：人可读的逐章速读 | ✅ |
| `docs/` | 本文件 | 仓库说明 | ✅ |

---

## 二、tools/ 脚本清单

### 核心管线（按步骤编号，编号即执行顺序）

| 脚本 | 作用 | 产物 |
|---|---|---|
| `s1_extract.py` | EPUB → 按卷/章/页重排页面 | `pages/`, `data/index.json` |
| `s3_ocr.py` | 逐页 OCR（2× LANCZOS 放大，rapidocr 本地 CPU） | `data/ocr.jsonl` |
| `s2c_heads.py` | 在**单格裁图**里让人工智能标头框，切出人头 | `chars/heads/`, `data/heads.jsonl` |
| `s6_page.py` | 逐页视觉结构化：格、镜头、人物外观、动作 | `data/pages.vlm.jsonl` |
| `s4_bubbles.py` | OCR 文本行聚成气泡，挂到格上；同格互斥约束 | `data/panels.jsonl` |
| `s4b_nameguard.py` | 名字校验：与人物卡发色锚点冲突的人名降级 | 改写 `panels.jsonl` |
| `s5_cluster.py` | 章内人物质聚类（属性词加权 Jaccard） | `data/clusters.json` |
| `s5_anchor.py` | 从台词抽「我叫X / 我是X」做姓名锚点 | `data/anchors.jsonl` |
| `s5_apply_anchors.py` | 锚点回灌到人物簇 | 簇的 `real` 字段 |
| `s5j_name_by_single.py` | 「单头格 + 台词喊名」→ 给头命名 | `data/head_names.json` |
| `s5e_person_clusters.py` | 全库人头本地聚类（发色+发型+头发直方图） | `data/person_clusters.json` |
| `s5f2_chapter_cast.py` | 章节人物表 v2（按出现强度+锚点强制入选） | `data/casts2.json` |
| `s5g_desc_rule.py` | 按外观描述规则筛人（人工给词，机器执行） | `data/rule_<名>.json` |
| `s5i2_scan_vote.py` | 单人扫描 v2：三种子头投票 | `data/scan2_*.json` |
| `s6b_attach_persons.py` | 把人物编号接回格子 | `panels.jsonl.persons` |
| `s6c_attach_names.py` | 把有证据的姓名挂到格子 | `panels.jsonl.named` |
| `s6d_name_panels.py` | 把姓名灌进每格（人名 + 编号 + 外观） | `panels.jsonl.char_names` |
| `s7_summary.py` | 单章汇总 → Markdown | `chapters/v*.md` |
| `s7_parallel.py` | 并发跑多章摘要（4 章约 34 秒） | 同上 |
| `s8_gallery.py` | 建人物图鉴：参考图 + 索引 | `data/chars/gallery.json` |
| `s9e_scan_named.py` | 已命名人物全书扫描 | `data/named_<名>.json` |
| `m1_run.py` | **总编排**：OCR → 视觉 → 后处理 → 摘要，支持断点续跑 | 全流程 |
| `vlm.py` | 模型调用封装（DashScope OpenAI 兼容端点） | — |

### 辅助工具（看数据、出图、出报告）

`overview.py`（章概览）、`stats.py`（进度与花费）、`merge_final.py`（合并扫描+规则+人工命名 → 人物页表）、`merge_map.py`（人物↔簇可视化）、`final_report.py`（人物页表 Markdown）、`name_person.py` / `export_to_name.py` / `import_names.py`（命名流程）、`gallery_find.py` / `gallery_sheet.py` / `person_table.py` / `sheets.py` / `cards_for.py` / `member_sheet.py` / `seed_picker.py` / `auto_seed.py` / `cand_sheet.py` / `cast_sheet.py`（各类出图）、`pair_check.py` / `assign_check.py` / `split_members.py`（人物比对与拆簇）、`show_facts.py` / `next_targets.py` / `repo_stats.py` / `tidy.py`（排查与整理）。

### 已知失败的路线（别再走）

| 尝试 | 结论 |
|---|---|
| 多模态 embedding 做人脸聚类 | 无关页面相似度 0.83–0.89，无区分度，**不可用** |
| 整页问「人物框/头部框」 | 一律退化成整格，**不可用**；必须在单格裁图里问 |
| OpenCV 人脸级联 | OpenCV 5 移除 CascadeClassifier，GitHub 又连不上，未成 |
| 关系图当参照图双图比对 | 模型全部判「无匹配」，跨画风零样本比对不可行 |
| 纯本地直方图聚类 | 3808 头 → 2479 簇，过分裂 |

---

## 三、data/ 关键文件

| 文件 | 内容 | 谁写 |
|---|---|---|
| `index.json` | 全书页索引（卷/章/页/尺寸/sha1） | s1 |
| `ocr.jsonl` | 逐页 OCR 文本行 + 坐标 | s3 |
| `heads.jsonl` | 逐格人头（页/格/描述/文件） | s2c |
| `pages.vlm.jsonl` | 逐页视觉结构化 | s6 |
| `panels.jsonl` | **主记录**：格 + 气泡 + 人物编号 + 姓名 | s4/s6b/s6c/s6d |
| `user_names.json` | **人工确认的人物映射**（唯一权威） | 人工 |
| `head_names.json` | 台词推出的名字及证据 | s5j |
| `anchors.jsonl` | 「我叫X」锚点 | s5 |
| `person_graph3.json` | 当前版人物图（146 人） | s5e/s5f2/s5h |
| `casts2.json` | 当前版章节人物表 | s5f2 |
| `final_persons.json` / `named_persons.md` | 最终人物页表 | merge_final / final_report |
| `rule_<名>.json` | 外观规则筛出的人 | s9g |
| `named_<名>.json` | 扫描命中 | s9e |

---

## 四、执行顺序（重要）

`s4_bubbles.py` 会**重建** `panels.jsonl`，因此挂人物/姓名的步骤必须在它之后：

```
s4_bubbles → s6b_attach_persons → s6c_attach_names → s6d_name_panels
            → s5_cluster → s5_anchor → s5_apply_anchors → s7_summary
```

`m1_run.py` 已按此顺序编排；单独手跑时务必照抄。

---

## 五、当前进度（2026-11-22）

- 已处理 **300 / 1028 页**（卷一 241 页 + 其它卷 59 页）
- 章摘要 **35 份**（卷一 28 章全带人名）
- 已命名人物：老君(47页) 清凝(36) 玄离(42) 无限(14) 郑先生(1)；
  模型自认但未人工确认：罗小黑 罗小白 阿根 谛听
- 姓名覆盖 185/1242 格、121/300 页
