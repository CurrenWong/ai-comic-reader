# chars/ 说明

这个目录放**人**相关的一切：裁图、图鉴、核对页、人物档案。
所有图片都是生成物（不进 git），可由 `pages/` + `data/` 重新生成。

## 一、先看这两份（人看的）

| 文件 | 是什么 | 怎么来的 |
|---|---|---|
| `人物档案.md` | 已确认人物的档案例：外观、代表图、出场页、身份证据、人工备注 | `python tools/util/build_profiles.py` |
| `人物核对.html` | 交互式核对页：看/改名/改描述/剔除错图，导出修正 | `python tools/util/build_viewer.py` |

核对流程：打开 `人物核对.html` → 改 → 「导出修正」→ 存成 `chars/修正.json`
→ `python tools/util/apply_corrections.py` → 自动重出档案与核对页。

## 二、目录

| 目录 | 内容 | 谁生成 |
|---|---|---|
| `heads/` | **单个人头裁图**，命名 `p0019_3_1.jpg` = 第 19 页、第 3 格、第 1 个人 | `step06_heads` |
| `gallery/` | **按簇编号分目录**（`v1c02-24` = 卷一第 2 章第 24 槽位），每个目录里是该簇的裁图副本 | `step19_gallery` |
| `img/` | **汇总拼图**（人物代表图集合、映射图、小结表），见下节 | `merge_final` / `merge_map` / `person_table` |
| `refs/` | 手工挑的参考图（35 张），用于种子比对 | 人工 / `auto_seed` |
| `temp/` | **临时文件，可随时删**，见下 | — |

## 三、img/ 里的拼图（当前有效）

| 文件 | 用途 |
|---|---|
| `img/final_清凝.jpg` `img/final_老君.jpg` `img/final_无限.jpg` `img/final_玄离.jpg` `img/final_郑先生.jpg` | 五个人物的代表图集合（每人一张拼图，挑图/复核用） |
| `img/merge_map.jpg` | 人物 ↔ 簇 的映射可视化，一眼看谁混进了谁 |
| `img/person_table.jpg` | 人物页数小结表 |
| `img/cast_sheet.jpg` | 各章人物表拼图 |

## 四、temp/ 里是什么

| 路径 | 内容 | 能不能删 |
|---|---|---|
| `temp/thumbs/` | 核对页用的去黑边缩略图（420px），由 `build_viewer.py` 生成 | 能，重跑会重建 |
| `temp/sheets/` | 早期调试用的一次性拼图：`who_cards`（身份证卡）、`seed_picker_*`、`set_*`、`rule_*`、`named_*`、`q01_vs_q04` 等 | 能，但注意 `named_*.jpg` 是当时的定案图，删了就没了 |

`temp/sheets/` 里值得知道来龙去脉的几张：

- `who_cards.jpg` —— 最早的身份证卡（头像+两格画面+台词+推测），人工点名的起点
- `seed_picker_1..4.jpg` —— 标准像挑选候选（Q01–Q08 各 9 张）
- `q01_vs_q04.jpg` / `q01_q04_qn.jpg` —— 老君 Q01 与 Q04 是否同一人的对比（结论：不同）
- `rule_老君.jpg` / `rule_无限.jpg` —— 外观规则筛出的命中图
- `named_老君.jpg` / `named_清凝.jpg` / `named_无限.jpg` —— 全书扫描命中拼图

## 五、已发现的问题（重要）

`heads/` 里的人头裁图**普遍带黑边**（平均 37% 纯黑，2103 张 >30%），
根因是模型返回像素坐标而代码按 0-1000 归一化处理，导致裁框越界。
详见 `docs/FINDINGS.md`「坐标越界」一节。

**影响**：核对页已用缩略图去黑边，人眼看不受影响；但模型比对时有效像素少，
是「同一人被拆成多簇」的原因之一。

## 六、常用命令

```bash
# 重建核对页（含缩略图）
python tools/util/build_viewer.py

# 重建人物档案
python tools/util/build_profiles.py

# 写回核对页导出的修正
python tools/util/apply_corrections.py --dry
python tools/util/apply_corrections.py

# 查看某人出现在哪些页
python tools/util/merge_final.py
```
