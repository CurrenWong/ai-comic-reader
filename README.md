# AI 漫画解读流水线（comic-reader）

把漫画页读成一份**可核对的结构化记录**：谁在场、在哪一格、说了哪句话、他/她是谁。

> 📌 **本仓库只包含方法与流水线**：原书页图、EPUB、抽出的头图**一律不入库**（版权），
> 需要评测请自备书源。仓库里的标注结果来自**人工逐张确认**，不是模型自动生成。

![解读流水线](docs/img/pipeline.svg)

---

## 一、它解决什么问题

漫画理解里最难的一环是「**认人**」：同一角色跨页出现，画风/角度/发型一直在变，
聚类会碎、检索会串。本仓库把这件事拆成可验证的流水线，并给出**诚实的失败边界**：

| 环节 | 做法 | 关键结论 |
|---|---|---|
| 切头 | YOLO 专用检测模型（`head_v20s_model.onnx`）+ 规则 + VLM 复核 | 4281 张头图 / 覆盖 1017 页 |
| 认人（**只信头框**） | 权威头框 ↔ 锚点同类 top3 均值 + 逐角色分位门限 | 身份**继承**自头框判定，不允许用人物框裁图顶替 |
| 台词归属 | VLM 看整页 + OCR 行号锚定 | 139 行台词 **100%** 落到具体人物或旁白，0 冲突 |
| 台词原文 | VLM 逐**气泡**重抄（输出「气泡→OCR 行号+原文」） | 修正 OCR 乱码与断行（如 `站娘有对` → `站娘有对象了吗？`） |
| 叙事 | 每页一张剧情卡（场景/要旨/在场/关键词） | 全本地生成，可复现 |

### 现在的成绩

![真值表分布](docs/img/truth_distribution.png)

| 项 | 数值 |
|---|---|
| 处理规模 | 1028 页 / 4 卷，OCR 全量，1017 页切头 4281 张 |
| **真值表（人工确认）** | **245 条** —— 清凝 89 · 老君 47 · 无限 47 · 玄离 23 · 明王 30 · 未知角色 9 |
| 覆盖页次 | 清凝 75 · 老君 41 · 无限 39 · 玄离 18 · 明王 23 页 |
| 身份模型对照（留一 1-NN，**206 个锚点**） | **SigLIP-B/16-224 92.2%** > CLIP ViT-B/32 87.9% > DINOv2-small 80.1% |
| 五页完整解读试点 | 26 格 / 80 气泡 / 139 行 → 精校后 70 条气泡；57 人，身份确认 15 · 疑似 1 · 未认出 41 |

> 身份模型成绩用的是**当前真值表里已有嵌入的 206 条**（清凝 89 / 老君 47 / 无限 47 / 玄离 23），
> 留一 1-NN；混淆矩阵与逐人数字见 [`docs/FINDINGS.md`](docs/FINDINGS.md) 与
> `chars/真值表验证.png`（纯数据图，不含原书素材）。

### 已知天花板（别踩）

* **老君 ↔ 无限 是天花板对**：SigLIP 92.2% 里剩下的错分绝大多数出在这两人之间，模型消解不了，只能人工。
* **嵌入相似度不能独立判身份**：锚点是「切出来的头」，人物框是「含身体/背景」，
  两者域不同，跨域检索必然掉分 —— 这也是为什么 D 层改成「对权威头框」而不是「裁人物框去检索」。
* **没进锚点池的头一律「未认出」**：这是刻意的口径（宁可标未知，不猜），
  不是 bug。想提覆盖率只有一条路：人工确认 → 入池 → 重跑。
* **OCR 不可直接当气泡用**：同一列相邻气泡靠几何很难分开，
  所以精校改成让模型直接吐「气泡 → 行号」映射，而不是本地猜。

---

## 二、流水线怎么走

```
EPUB ──step01_unpack──► pages/ + data/index.json
      ──step02_ocr────► data/ocr.jsonl                （OCR 文本行）
      ──step03_page_vlm► data/pages.vlm.jsonl          （画面结构：格/人物/动作）
      ──step04_bubbles─► 气泡挂格（几何聚类）
      ──step06_heads───► data/heads_v4.jsonl           （YOLO 切头）
      ──step06b────────► 头图身份判定（SigLIP + 门限）
      ──step07~16──────► 聚类 / 锚点 / 挂名           （历史路线，现以真值表为准）
      ──真值表─────────► data/truth_final.json         ← **唯一权威**
      ──解读流水线─────► B 台词 → C 联合判定 → D 身份 → E 叙事 → F 校验 → G 产出
```

* **唯一真值表**：`data/truth_final.json`。所有脚本从它读，不另存副本；
  历史版本（v2/v3/K 聚类）全部作废，只在 `data/_superseded/` 留档。
* **口径 A（身份只信头框）**：头框没过门限但接近时标「疑似」，其余一律「未认出」。

---

## 三、快速开始

```bash
git clone <this-repo> comic-reader && cd comic-reader
python -m venv .venv && . .venv/Scripts/activate     # Windows
pip install numpy pillow torch transformers openai    # VLM 走 DashScope 兼容端点
```

**书源自备**：把 EPUB 放到 `src/`，然后

```bash
python tools/pipeline/step01_unpack.py      # → pages/ + data/index.json
python tools/pipeline/step02_ocr.py         # → data/ocr.jsonl（需 rapidocr-onnxruntime）
python tools/pipeline/step03_page_vlm.py    # → data/pages.vlm.jsonl（需 DASHSCOPE_API_KEY）
python tools/pipeline/step06_heads.py       # → data/heads_v4.jsonl（需 models/*.onnx）
```

想直接看**解读流水线**怎么用（本地已有数据时）：

```bash
python tools/util/fix_pages5_bubbles.py        # 台词精校：逐气泡重抄（每页 1 次 VLM）
python tools/util/fix_pages5_speakers.py       # 按行重算气泡说话人（纯本地）
python tools/util/build_pages5_full_interp.py  # 合成完整解读（画面叙述+台本+身份+汇总）
python tools/util/make_pages5_unknown_sheet.py # 待确认头图拼图（人工一眼判定）
python tools/util/md2png.py <报告.md>          # 渲染交付 PNG（无头浏览器）
```

---

## 四、仓库结构

| 路径 | 内容 |
|---|---|
| `tools/pipeline/` | **主线管线** step01–step20 + `run_all.py`（每步一个文件，可单跑） |
| `tools/util/` | **当前在用**的辅助脚本（真值表渲染 / 嵌入验证 / 交付渲染 / 体检…），每个在 `docs/REPO.md` 第二节有一句话说明 |
| `tools/scratch/` | **历史归档**：被取代或一次性的脚本，不维护、不要引用（README 里有归档原因） |
| `data/` | `truth_final.json`（唯一真值表）+ 索引/OCR/画面结构/头图/嵌入向量 |
| `chars/` | 真值表交付物（`.md` / `.png`）与人物图像（图像本地保留，不入库） |
| `chapters/` | 章节梗概（分析产物） |
| `docs/` | 仓库地图、结论与教训、管线说明、标注流程、整理记录；`docs/img/` 是自绘管线图与纯数据图表 |
| `models/` | 切头模型配置（`.onnx` 权重不入库，见 `.gitignore`） |
| `chars/` | 真值表交付物（`.md`；配图含原书裁切素材，**不入库**） |
| `_trash/` | 清理回收站（不入库，确认无误后可删） |

---

## 五、文档索引

| 想看什么 | 看哪份 |
|---|---|
| 每个目录放什么、在用脚本清单、**加新角色的 SOP** | [`docs/REPO.md`](docs/REPO.md) |
| 所有实验结论与教训（含失败路线） | [`docs/FINDINGS.md`](docs/FINDINGS.md) |
| 主线 20 步的输入输出 | [`docs/PIPELINE.md`](docs/PIPELINE.md) |
| 当前进度与识别能力实测 | [`docs/当前状态.md`](docs/当前状态.md) |
| 人工标注角色身份的流程 | [`docs/角色标注流程.md`](docs/角色标注流程.md) |
| 整理记录（什么被移走、怎么回滚） | [`docs/CLEANUP.md`](docs/CLEANUP.md) |
| 视觉解读方案与逐话梗概 | [`docs/视觉解读方案.html`](docs/视觉解读方案.html) · [`docs/逐话梗概.md`](docs/逐话梗概.md) |

---

## 六、数据与版权

* **不含原书内容**：EPUB、页图、抽出的头图、参考图一律不入库（见 `.gitignore`）。
* `data/` 下入库的是**分析产物**：页号索引、OCR 文本行、画面结构描述、头图**元数据**（文件名/页码/框）、
  人工标注的角色归属。
* `chapters/`、`docs/逐话梗概.md` 是基于本书的**分析与梗概文字**，属本仓库作者的原创整理。
* 角色名与情节归属著作权归原作品权利人所有；本仓库仅做技术方法展示。
* 若要引用，请注明原作品出处，并遵守原作品授权条款。

## 七、License

代码与文档：[MIT](LICENSE)。原作品内容不在授权范围内。
