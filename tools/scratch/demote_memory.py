# -*- coding: utf-8 -*-
"""热层瘦身：AI漫画解读整段降到冷存储，只留 4 行要点 + 索引行。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()
i = s.find('## AI漫画解读（D:\\Project\\AI_comic_reader）')
assert i > 0
HOT = """## AI漫画解读（D:\\Project\\AI_comic_reader）

- 真值表 `data/truth_final.json`（163 条：清凝83/老君40/无限18/玄离22）；
  头图 `chars/temp/heads_v4/`（3414 张）；1458 簇，已确认 37 簇 / 未确认 1421 簇。
- 聚类 = 层次+average+余弦+`fcluster(t=0.10)`（**不是 HDBSCAN**）；标注意在「零跨人簇」。
- **唯一能用的自动方法 = 有监督归属**（`supervised_attr.py`，逐张 97.5%、逐簇留一 4/4）——
  **只排优先级，占比 <60% 不可信**；任何自动方法先留一验证。
- VLM 描述会不准（冲突以用户为准）；本机模型看不了图。细节 → `memory/cold/ai-reader-pipeline.md`
"""
s = s[:i] + HOT

# 项目状态表加一行
old_row = '| 投资实务四书入库 | 4 本已入库 + 4 篇导读；中间产物 `D:\\bookwork\\` 可删 | `book-ingest-and-epub-pipeline.md` |'
new_row = (old_row + '\n| AI漫画解读 | 真值表 163 条 / 1458 簇 / 已确认 37 簇；'
           '有监督归属是唯一可用自动法（只排优先级） | `ai-reader-pipeline.md` |')
if old_row in s:
    s = s.replace(old_row, new_row)

# 冷记忆索引加一行
old_c = '| `project-details.md` | 各项目完整进展、硬事实、待办 |'
new_c = (old_c + '\n| `ai-reader-pipeline.md` | AI漫画解读：聚类参数与 BCubed、HDBSCAN 实测、'
         '五种失败方法与数值、有监督归属、素材事实、md2png 两个坑 |')
if old_c in s:
    s = s.replace(old_c, new_c)

io.open(P, 'w', encoding='utf-8').write(s)
s2 = io.open(P, encoding='utf-8').read()
print('热层 行数 %d / 200，%.1f KB / 20 KB' % (len(s2.splitlines()),
                                            len(s2.encode('utf-8')) / 1024))
