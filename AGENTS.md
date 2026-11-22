# 工作区

这是 AI 漫画解读项目。先读这几份：

- `docs/REPO.md` —— 目录结构、数据在哪、哪些别动
- `docs/PIPELINE.md` —— 主线 20 步，每步输入输出与成本
- `docs/FINDINGS.md` —— 踩过的坑（**动手前必读**）
- `docs/OPERATIONS.md` —— 跑量、并发、成本、失败重试
- `docs/ENV.md` —— Python 环境、依赖、API 怎么配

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

## 数据

- 人工确认过的名字只写 `data/user_names.json`，不要改 `head_names.json`（那是机器推断）。
- `panels.jsonl` 是主记录，但凡是 `step04` 之后新增的字段，重跑 `step04` 会被清空。
- 生成物（`pages/`、`chars/`、`chapters/`、`ocr.jsonl` 等）不进 git。

## 别动

- `data/user_names.json`（人工结论，没有备份就没了）
- `epub/`、`pages/`（原始素材）
- `data/anchors.jsonl` 里手写的那几行
