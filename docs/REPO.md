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


---

## 二、tools/ 三层

### `tools/pipeline/` — 主线（20 步，编号即顺序）

见 [`PIPELINE.md`](PIPELINE.md)。一句话：`run_all.py` 是编排器，`vlm.py` 是唯一模型客户端。

| 步骤 | 作用 | 产物 |
|---|---|---|
| step01_unpack | EPUB → 按卷/章/页重排 | `pages/`, `index.json` |
| step02_ocr | 逐页 OCR（2× 放大，本地） | `ocr.jsonl` |
| step03_page_vlm | 逐页视觉结构化 | `pages.vlm.jsonl` |
| step04_bubbles | 气泡聚类并挂到格（调 step05 校验名字） | `panels.jsonl` |
| step05_name_guard | 人名与发色锚点冲突则降级 | 被 step04 调用 |
| step06_heads | 单格裁图里切人头（3×） | `heads.jsonl` |
| step07_head_clusters | 全库人头聚类 | `person_clusters.json` |
| step08_chapter_clusters | 章内人物质聚类 | `clusters.json` |
| step09_cast | 章节人物表（强度+锚点强制） | `casts2.json` |
| step10_rules | 外观规则筛人（人工给词） | `rule_<名>.json` |
| step11_anchors | 「我叫X」姓名锚点 | `anchors.jsonl` |
| step12_apply_anchors | 锚点回灌到簇 | — |
| step13_name_by_single | 单头格+喊名 → 给头命名 | `head_names.json` |
| step14_attach_persons | 人物编号接回格 | `panels.jsonl.persons` |
| step15_attach_names | 有证据姓名挂格 | `panels.jsonl.named` |
| step16_attach_char_names | 姓名灌进每格 | `panels.jsonl.char_names` |
| step17_summary | 章摘要 | `chapters/v*.md` |
| step18_summary_parallel | 并发版摘要 | 同上 |
| step19_gallery | 人物图鉴（参考图+索引） | `chars/gallery/`, `gallery.json` |
| step20_scan_named | 已命名人物全书扫描 | `named_<名>.json` |

### `tools/util/` — 工具（看数据、出图、出报告）

| 脚本 | 作用 |
|---|---|
| `stats.py` | 进度、覆盖率、token 消耗 |
| `overview.py` | 按卷出章概览 |
| `merge_final.py` / `final_report.py` | 合并扫描+规则+人工命名 → 人物页表 |
| `merge_map.py` | 人物 ↔ 簇 可视化（一眼看出是否混人） |
| `name_person.py` / `export_to_name.py` / `import_names.py` | 命名流程（单条 / 批量 CSV） |
| `cards_for.py` / `sheets.py` / `member_sheet.py` | 出证卡、代表图集合、簇成员大图 |
| `seed_picker.py` / `auto_seed.py` | 标准像挑选 |
| `gallery_find.py` / `gallery_sheet.py` / `person_table.py` | 图鉴查询与出图 |
| `pair_check.py` / `assign_check.py` / `split_members.py` | 两两比对、归属判断、混合簇拆分 |
| `show_facts.py` | 打印某页喂给模型的「事实行」 |
| `next_targets.py` | 列出还没命名的头部簇 |
| `repo_stats.py` / `tidy.py` / `fix_depth.py` / `fix_refs.py` / `final_renumber.py` | 仓库自检与重构辅助 |
| `build_viewer.py` | 生成 `chars/人物核对.html`（看/改描述、剔除错图、导出修正） |
| `apply_corrections.py` | 把核对页导出的 `修正.json` 写回 `user_names.json` / `person_desc_edits.json` |
| `head_bbox.py` | 计算人头裁图的去黑边内容框，缓存到 `data/head_bbox.json` |
| `build_profiles.py` / `check_profiles.py` | 合成并校验 `chars/人物档案.md`：外观、代表图、页表、证据一处看全 |

### `tools/scratch/` — 归档（不再维护）

一次性补丁（`patch_*.py`）、探索脚本（`probe_*.py`）、被取代的 v1 实现。
留着是为了查历史，**不要在新流程里引用**。

---

## 三、data/ 关键文件

| 文件 | 内容 | 谁写 |
|---|---|---|
| `index.json` | 全书页索引（卷/章/页/尺寸/sha1） | step01 |
| `ocr.jsonl` | 逐页 OCR 文本行 + 坐标 | step02 |
| `heads.jsonl` | 逐格人头（页/格/描述/文件） | step06 |
| `pages.vlm.jsonl` | 逐页视觉结构化 | step03 |
| `panels.jsonl` | **主记录**：格 + 气泡 + 人物编号 + 姓名 | step04/14/15/16 |
| `user_names.json` | **人工确认的人物映射（唯一权威）** | 人工 |
| `head_names.json` | 台词推出的名字及证据 | step13 |
| `anchors.jsonl` | 「我叫X」锚点 | step11 |
| `person_graph3.json` | 当前人物图（146 人） | step07/09 |
| `casts2.json` | 当前章节人物表 | step09 |
| `final_persons.json` / `named_persons.md` | 最终人物页表 | util/merge_final / final_report |
| `rule_<名>.json` | 外观规则筛出的人 | step10 |
| `named_<名>.json` | 全书扫描命中 | step20 |
| `chars/人物档案.md` | 已确认人物的档案例（外观/图/页表/证据），自动合成勿手改 | util/build_profiles |
| `chars/img/*.jpg` | 汇总拼图：`final_<名>`（代表图集合）、`merge_map`、`person_table`、`cast_sheet` | util/merge_final / merge_map / person_table |
| `chars/temp/` | 临时缩略图与一次性拼图，可删 | build_viewer / 人工 |

## 四、执行顺序（详见 PIPELINE.md）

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
