# -*- coding: utf-8 -*-
"""按新结构重写 docs/REPO.md 的 tools 与 data 两节。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SEC = """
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
"""


def main():
    p = os.path.join(ROOT, 'docs', 'REPO.md')
    s = io.open(p, encoding='utf-8').read()
    # 砍掉旧的「二、tools 清单」到「四、执行顺序」之前
    i = s.find('## 二、tools/')
    j = s.find('## 四、执行顺序')
    if i < 0 or j < 0:
        print('结构不符，未改：', i, j)
        return
    s = s[:i] + SEC + '\n' + s[j:]
    # 执行顺序一节改为指向 PIPELINE
    s = s.replace('## 四、执行顺序（重要）', '## 四、执行顺序（详见 PIPELINE.md）')
    io.open(p, 'w', encoding='utf-8').write(s)
    print('REPO.md 已重写 tools/data 两节，长度', len(s))


if __name__ == '__main__':
    main()
