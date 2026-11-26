# 主线（Pipeline）

只有一条主线，20 步，编号即顺序。所有脚本在 `tools/pipeline/`，命名 `stepNN_动作.py`。

```
EPUB
 │
 ├─ step01_unpack        → pages/ + data/index.json            拆包、按卷/章/页重排
 ├─ step02_ocr           → data/ocr.jsonl                      逐页 OCR（本地 CPU）
 ├─ step03_page_vlm      → data/pages.vlm.jsonl                逐页视觉结构化（格/人物/动作）
 ├─ step06_heads         → data/heads.jsonl + chars/heads/     ★单格切人头（专用检测模型）
 │                          = 格图 ×3 放大 → YOLO `models/head_v20s_model.onnx` 检测
 │                            → 规则过滤（边长/宽高比/面积）→ 多候选格交 VLM 复核
 │                              （剔非头 + 写外貌描述；单候选免校验；没提到的候选丢弃）
 │                          ⚠️ 权威头图库 `chars/temp/heads_v4/`（3414 张）**就是这条管线切的**
 │                             （逐格记录 `data/tmp/heads_full.jsonl`，4274 格 / 3387 头）。
 │                             **禁止**再用 VLM 直切：5 页实测 VLM 直切 81~97 框 vs 正确 33~35 头，
 │                             且混入气泡/整格。历史实现见提交 0da1d6f 的 heads_yolo_verify.py
 ├─ step06b_head_identity → data/head_identity.jsonl            给头判身份（SigLIP top3 均值）
 │                          统计量 = 该类锚点 top3 余弦均值（留一）；门限 τ=0.90
 │                          → 239 条留一自检：判对 84.9% / 精度 96.2%
 │                          **可切更强口径**：`--scorer whiten`（PCA 白化）/`ensemble`
 │                          （3 模型集成）+ `--thr-mode quantile`（逐角色 FPR 分位门限）
 │                          → ensemble 自检：判对 **90.8%** / 精度 96.0%（默认仍 top3 不变）
 │                          ⚠️ 真值表每个键都是一"类"，含 **未知角色**（用户确认的非五人桶）
 │                          锚点 = data/truth_final.json（唯一权威）；嵌入缓存增量维护
 │                          簇只在已知侧不过关时**兜底**；禁用质心/簇心竞争（召回会掉到 50%）
 ├─ step04_bubbles       → data/panels.jsonl                   气泡聚类、挂到格上（内部调用 step05 名字校验）
 │                          step05_name_guard：人名与发色锚点冲突时降级，被 step04 调用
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
 │                          ⚠️ 这两个产物在 2026-11-23 整理时已移入 `_trash/`（未重建）；
 │                          当前的人物身份库走「真值表 + 人物卡」路线，见 docs/REPO.md
 └─ step20_scan_named    → data/named_<名>.json                已命名人物全书扫描
```

`run_all.py` 是编排器，按上面顺序串起来，支持断点续跑（按 sha1 / file 判重）。
`vlm.py` 是唯一的模型客户端（视觉 `qwen3-vl-plus`、文本 `qwen-plus`）。
`heads_source.py` 是**头图记录的唯一来源解析**：权威 `data/heads_v4.jsonl`（step06 产出，
4274 格 / 3387 头 / 带 chapter），旧版 `data/heads.jsonl` 只在权威缺失时兜底。
step07 / 09 / 10 / 13 / 14 / 16 / 20 都经它读头记录，**不要在步骤里硬写路径**。

---

## 三种日常任务

### 1）跑一卷新内容

```bash
python tools/pipeline/run_all.py --vol 2 --upto 28 --workers 3
```

```bash
# 切头（专用检测模型；全库权威库 = chars/temp/heads_v4）
python tools/pipeline/step06_heads.py --heads-dir chars/temp/heads_v4 \
       --out data/tmp/heads_full.jsonl --workers 4
# 只重跑几页（不覆盖权威库）
python tools/pipeline/step06_heads.py --pages 48,236,718,875,957 --workers 4 \
       --heads-dir chars/temp/pilot_heads --out data/tmp/pilot_heads.jsonl

# 判身份（SigLIP top3 均值，τ=0.90；跑完会打自检：留一判对率/精度）
python tools/pipeline/step06b_head_identity.py
python tools/pipeline/step06b_head_identity.py --tau 0.93      # 更保守（精度 99.4%）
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
# 看图填名 → 旧的 import_names / build_viewer 那套脚本已在 2026-11-23 删除
# （只能从 git 历史取回）。人工确认现在走「真值表 + 人物卡」路线：
#   1) 出候选与拼图：tools/util/add_character.py / name_clues.py
#   2) 人工在图上圈定 → 写进 data/truth_final.json（参考 tools/scratch/add_mingwang_truth.py）
#   3) 改完必须：tools/util/render_truth_md.py + render_truth_final.py + final_checkup.py
python tools/pipeline/step16_attach_char_names.py
python tools/pipeline/step18_summary_parallel.py --chapters <章名>
```

见 [角色标注流程.md](角色标注流程.md)。

人工确认的**唯一权威文件**是 `data/user_names.json`（与 `data/truth_final.json` 各管一段：
前者管「panels 里的人名」，后者管「头图属于谁」）：

```json
{"清凝": {"pids": ["Q05","Q06","Q07"],
          "extra_members": ["chars/temp/heads_v4/0205_1_1.jpg"],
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
| step06 | `heads.jsonl` + 裁图 | **0（检测是本地 ONNX）**，仅多候选格 1 次 VLM（单候选免校验） |
| step06b | `head_identity.jsonl` | 0（本地 embedding + 最近邻；首次跑要编码头图） |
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
python tools/util/final_checkup.py   # 真值表一致性 + 关键资产 + 渲染（改完必跑）
python tools/util/smoke_test.py      # 全脚本语法 + 真值表链路 + 工具链冒烟（大改后跑）
python tools/util/emb_report.py      # 嵌入模型评估报告
python tools/util/verify_siglip.py   # N 类留一 1-NN + 混淆矩阵
```

> 旧的 `tools/util/stats.py`、`show_facts.py`、`merge_final.py` 已在 2026-11-23 随 167 个
> 脚本一起删除（git 历史可取回），所以上面三条老的健康检查不再可用。

判断是否健康的三条：

1. `data/truth_final.json` 的 `total` = Σ`n` = Σ`files`（`final_checkup.py` 会查）
2. `panels.jsonl` 的 `unattached bubbles` 应 < 2%
3. 任意章的 `chapters/*.md` 里「存疑」不该全是 `action=unknown`
