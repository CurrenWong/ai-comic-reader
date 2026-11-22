# 主线（Pipeline）

只有一条主线，20 步，编号即顺序。所有脚本在 `tools/pipeline/`，命名 `stepNN_动作.py`。

```
EPUB
 │
 ├─ step01_unpack        → pages/ + data/index.json            拆包、按卷/章/页重排
 ├─ step02_ocr           → data/ocr.jsonl                      逐页 OCR（本地 CPU）
 ├─ step03_page_vlm      → data/pages.vlm.jsonl                逐页视觉结构化（格/人物/动作）
 ├─ step06_heads         → data/heads.jsonl + chars/heads/     单格切人头（3× 放大后问头）
 ├─ step04_bubbles       → data/panels.jsonl                   气泡聚类、挂到格上（内部调用 step05 名字校验）
 ├─ step07_head_clusters → data/person_clusters.json           全库人头聚类（发色+发型+直方图）
 ├─ step08_chapter_clusters → data/clusters.json               章内人物质聚类
 ├─ step09_cast          → data/casts2.json                    章节人物表（按强度+锚点强制）
 ├─ step10_rules         → data/rule_<名>.json                 外观规则筛人（人工给词）
 ├─ step11_anchors       → data/anchors.jsonl                  「我叫X」姓名锚点
 ├─ step12_apply_anchors → 回灌到簇                            锚点 → 簇命名
 ├─ step13_name_by_single → data/head_names.json               单头格+台词喊名 → 给头命名
 ├─ step14_attach_persons → panels.jsonl.persons               人物编号接回格子
 ├─ step15_attach_names   → panels.jsonl.named                 有证据的姓名挂到格
 ├─ step16_attach_char_names → panels.jsonl.char_names         姓名灌进每格
 ├─ step17_summary       → chapters/v*.md                       章摘要（一句话/逐页/存疑/人物）
 ├─ step18_summary_parallel → 同上（并发版，4 章约 35 秒）
 ├─ step19_gallery       → data/chars/gallery.json + chars/gallery/   人物图鉴
 └─ step20_scan_named    → data/named_<名>.json                已命名人物全书扫描
```

`run_all.py` 是编排器，按上面顺序串起来，支持断点续跑（按 sha1 / file 判重）。
`vlm.py` 是唯一的模型客户端（视觉 `qwen3-vl-plus`、文本 `qwen-plus`）。

---

## 三种日常任务

### 1）跑一卷新内容

```bash
python tools/pipeline/run_all.py --vol 2 --upto 28 --workers 3
```

会对该卷每页依次做 OCR + 视觉结构化，然后逐章做后处理与摘要。
断点续跑：OCR 按页 sha1、视觉按文件名判重，中断后重跑同命令即可。

### 2）只重出摘要（改了提示词/姓名）

```bash
python tools/pipeline/step18_summary_parallel.py --chapters 清凝,无限,医者 --workers 4
```

### 3）给人物命名（人工那一步）

```bash
# 出候选表
python tools/util/export_to_name.py --min-pages 3 --limit 40
# 看图填名（或直接改 data/user_names.json）
python tools/util/import_names.py --apply
# 生效：重挂姓名 + 重出摘要
python tools/pipeline/step16_attach_char_names.py
python tools/pipeline/step18_summary_parallel.py --chapters <章名>
```

人工确认的**唯一权威文件**是 `data/user_names.json`：

```json
{"清凝": {"pids": ["Q05","Q06","Q07"],
          "extra_members": ["chars/heads/p0205_1_1.jpg"],
          "note": "Q05/Q06 用户指认；Q02 簇人工拆分…"}}
```

`pids` = 整簇归属；`extra_members` = 从混合簇里挑出来的单个头。

---

## 依赖与顺序（重要）

`step04_bubbles` 会**重建** `panels.jsonl`，因此挂人物/姓名的步骤必须在它之后：

```
step04 → step14 → step15 → step16 → step08 → step11 → step12 → step17
```

`run_all.py` 已按此顺序编排；手跑时照抄。乱序会导致姓名被静默清空（踩过一次）。

---

## 每步的产出与成本

| 步骤 | 产物 | 成本 |
|---|---|---|
| step01 | `pages/` + `index.json` | 秒级 |
| step02 | `ocr.jsonl` | 本地 CPU 5.5 s/页，全书约 94 分钟 |
| step03 | `pages.vlm.jsonl` | 1 次/页，约 2.7k in / 1.3k out |
| step06 | `heads.jsonl` + 裁图 | 1 次/格 ≈ 4 次/页 |
| step04 | `panels.jsonl` | 毫秒级（纯算法） |
| step07/08/09 | `person_clusters` / `clusters` / `casts2` | 本地计算 + 少量调用 |
| step10 | `rule_<名>.json` | 0（纯文本匹配） |
| step11/13 | `anchors` / `head_names` | 0（正则） |
| step14/15/16 | `panels.jsonl` 三个字段 | 0（本地） |
| step17 | `chapters/*.md` | 1 次/章，约 4k in / 1.5k out |
| step20 | `named_<名>.json` | 结论验证：每候选 3 票 |

---

## 健康检查

```bash
python tools/util/stats.py        # 覆盖率、token、文件数
python tools/util/show_facts.py 19,222   # 某页喂给模型的"事实行"，查姓名是否进上下文
python tools/util/merge_final.py # 重算人物页表
```

判断是否健康的三条：

1. `stats.py` 里 OCR 与 VLM 页数应一致
2. `panels.jsonl` 的 `unattached bubbles` 应 < 2%
3. 任意章的 `chapters/*.md` 里「存疑」不该全是 `action=unknown`
