# -*- coding: utf-8 -*-
"""把 AI漫画解读 的项目状态更新到最新（真值表 163 条 + 聚类方法 + 硬结论）。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()

OLD_START = '## AI漫画解读（D:\\Project\\AI_comic_reader）'
i = s.find(OLD_START)
assert i > 0, '找不到项目段'
head, tail = s[:i], s[i:]
# 项目段到下一个 '## ' 结束
j = tail.find('\n## ', 1)
rest = tail[j:] if j > 0 else ''
NEW = """## AI漫画解读（D:\\Project\\AI_comic_reader）

- **唯一真值表 = `data/truth_final.json`**（**163 条：清凝83 / 老君40 / 无限18 / 玄离22**，
  2026-11-23）。79% 来自用户逐簇人眼核对（1294清凝、1346老君、1153玄离、1108老君），
  其余为最初的确认图 + 点名/上传图。旧的 K 簇表/v2/v3 已作废，在 `data/_superseded/`。
- **唯一头图目录 = `chars/temp/heads_v4/`**（3414 张，命名 `PAGE_PANEL_HEAD.jpg`）。
  旧目录已删（`_trash/` 也已按用户指示 rmdir 清掉）。
- 交付物：`chars/真值表.md/.png`、`chars/头图分族统计.md/.png`、
  `chars/头图SigLIP聚类.md`、`chars/头图聚类/`（拼图与清单，含 `清单.md`）。
- **聚类方法（务必记住，用户问过）**：`tools/util/cluster_heads.py` 用
  **scipy 层次聚类 + 固定阈值切树** —— `linkage(pdist(Z,'cosine'),'average')` +
  `fcluster(t=0.10)`（相似度 0.90）。**不是 HDBSCAN**（实测 15 组参数只会切成 2–5 个
  簇、四人全挤一簇，最佳 F1 0.559 < 层次 0.751；且 sklearn BallTree 不支持 cosine，
  必须 `metric='precomputed'`）。阈值 0.10 是**故意选的**：它给零跨人簇（纯度 1.000），
  人眼逐簇标注需要这个；同人被切成多个纯簇无所谓。
- **红线：四种自动归类法全部失败，任何自动方法必须先在该人已确认簇上留一验证。**
  ① SigLIP 嵌入（老君↔无限 不可分）②VLM 描述画像（被「短发」这类通用词支配）
  ③簇级相似度分组（同人/异人两条带只差 0.019）④剧情名字共现（1/4 命中，
  因为文本说的是"在讨论谁"不是"画的是谁"）。**身份只能人眼看图。**
- 判据「白带→无限、黑带→老君」**已作废**（老君白带 7 张 > 无限 1 张）。
- **VLM 描述会不准**（`heads_full.jsonl` 的 desc 漏特征/写错额带颜色）：
  与用户标注冲突时**一律以用户为准**，不许拿描述质疑用户。
- **本机模型当前无法看图**（多模态被剥离）；但仓库有文本层可读剧情：
  `panels.jsonl`(1027页摘要)、`pages.vlm.jsonl`(1017页/4274格分镜)、`ocr.jsonl`(仅277页)。
- 进度：1458 簇 / 3414 张；已确认角色的簇 37 个（572 张 = 16.8%），
  未确认 1421 簇（2842 张 = 83.2%）；未确认且 ≥11 张的 19 个已全部发用户核对。
"""
io.open(P, 'w', encoding='utf-8').write(head + NEW + rest)
print('MEMORY.md 项目段已重写')
s2 = io.open(P, encoding='utf-8').read()
print('行数 %d / 200，%.1f KB / 20 KB' % (len(s2.splitlines()),
                                        len(s2.encode('utf-8')) / 1024))
