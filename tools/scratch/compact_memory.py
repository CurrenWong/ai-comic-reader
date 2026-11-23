# -*- coding: utf-8 -*-
"""压缩 MEMORY.md 的项目段，回到预算内（≤200 行）。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()
old_start = '## AI漫画解读（D:\\Project\\AI_comic_reader）'
i = s.find(old_start)
j = s.find('\n## ', i + 1)
NEW = """## AI漫画解读（D:\\Project\\AI_comic_reader）

- **唯一真值表 = `data/truth_final.json`**（**163 条：清凝83 / 老君40 / 无限18 / 玄离22**）。
  79% 来自用户逐簇人眼核对（1294清凝、1346/1108老君、1153玄离）。旧 K 簇/v2/v3 全部作废。
- **唯一头图目录 = `chars/temp/heads_v4/`**（3414 张 `PAGE_PANEL_HEAD.jpg`）。旧目录与
  `_trash/` 均已清除。交付物：`chars/真值表.md/.png`、`chars/头图分族统计.md/.png`、
  `chars/头图SigLIP聚类.md`、`chars/头图聚类/`（拼图 + `清单.md`）。
- **聚类方法**：`tools/util/cluster_heads.py` = scipy **层次聚类 + 固定阈值切树**
  （`linkage(pdist(Z,'cosine'),'average')` + `fcluster(t=0.10)`，即相似度 0.90）。
  **不是 HDBSCAN**（实测只会切 2–5 簇、四人挤一块，F1 0.559 < 层次 0.751；
  sklearn BallTree 不支持 cosine，须 `metric='precomputed'`）。阈值 0.10 是**故意**的：
  零跨人簇（纯度 1.000），人眼逐簇标注需要；同人切成多个纯簇无所谓。
- **红线：四种自动归类法全失败，任何自动方法必须先在该人已确认簇上留一验证。**
  ①SigLIP 嵌入（老君↔无限 不可分）②VLM 描述画像（被「短发」等通用词支配）
  ③簇级相似度分组（同人/异人两条带只差 0.019）④剧情名字共现（1/4 命中）。
  **身份只能人眼看图。** 判据「白带→无限、黑带→老君」已作废（老君白带 7 > 无限 1）。
- **VLM 描述会不准**（`heads_full.jsonl` 的 desc）：与用户标注冲突**一律以用户为准**，
  不许拿描述质疑用户。**本机模型无法看图**（多模态被剥离）；但文本层可读剧情：
  `panels.jsonl`(1027页摘要)、`pages.vlm.jsonl`(1017页/4274格)、`ocr.jsonl`(277页)。
- 进度：1458 簇 / 3414 张；已确认角色 37 簇（572 张 = 16.8%），未确认 1421 簇（83.2%）；
  未确认且 ≥11 张的 19 个已全部发用户，等他逐个报归属。
"""
io.open(P, 'w', encoding='utf-8').write(s[:i] + NEW + s[j:])
s2 = io.open(P, encoding='utf-8').read()
print('行数 %d / 200，%.1f KB / 20 KB' % (len(s2.splitlines()),
                                        len(s2.encode('utf-8')) / 1024))
