# -*- coding: utf-8 -*-
"""把项目段重写得更紧凑，压到 200 行以内。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()
i = s.find('## AI漫画解读（D:\\Project\\AI_comic_reader）')
j = s.find('\n## ', i + 1)
NEW = """## AI漫画解读（D:\\Project\\AI_comic_reader）

- **唯一真值表 = `data/truth_final.json`**（163 条：清凝 83 / 老君 40 / 无限 18 / 玄离 22）。
  多数由用户逐簇人眼核对得来（1294清凝、1346/1108老君、1153玄离）；旧 K 簇/v2/v3 已作废。
- **唯一头图目录 = `chars/temp/heads_v4/`**（3414 张）。旧目录与 `_trash/` 均已清除。
- **交付偏好：给用户的报告一律渲染成 PNG 再发，不要发 .md**。命令
  `python tools/util/md2png.py --all`，输出到 md 同级的 `png/` 子目录（放旁边会与图表版
  PNG 撞名）；用系统 Edge/Chrome 整页截图 + 128 色量化；超长自动分页（clip 必须配 full_page）。
- **聚类方法**：`tools/util/cluster_heads.py` = scipy 层次聚类 + 固定阈值切树
  （`linkage(pdist(Z,'cosine'),'average')` + `fcluster(t=0.10)`，相似度 0.90）。
  **不是 HDBSCAN**（实测只切 2–5 簇、四人挤一块；BallTree 不支持 cosine，须 precomputed）。
  阈值 0.10 是故意的：零跨人簇（纯度 1.000），人眼逐簇标注需要；同人切成多个纯簇无所谓。
- **红线：五种无监督法全失败，且任何自动方法必须先在该人已确认簇上留一验证。**
  ①SigLIP 嵌入 ②VLM 描述画像 ③簇级相似度分组（两条带只差 0.019）④剧情名字共现（1/4）
  ⑤无监督降维（11 种全变差）。「白带→无限、黑带→老君」判据已作废（老君白带 7 > 无限 1）。
- **✅ 唯一通过验证的方法 = 有监督归属**（`tools/util/supervised_attr.py`）：逐张留一逻辑
  回归 97.5%（类中心 94.3%）、老君 90%→100%；逐簇留一 4/4 复现用户答案；LDA 降到 3 维
  仍 96.9%（无监督 PCA-32 却毁掉聚类）→ **降维错在"无监督"**。只用来排优先级：
  票型占比 <60% 不可信（1346 仅 8:7 险胜），最终仍人眼定。
- **VLM 描述会不准**：与用户标注冲突一律以用户为准。**本机模型无法看图**（多模态被剥离）；
  文本层可读剧情：`panels.jsonl`(1027页摘要)、`pages.vlm.jsonl`(1017页/4274格)。
- 进度：1458 簇 / 3414 张；已确认角色 37 簇（572 张 = 16.8%），未确认 1421 簇（83.2%）；
  未确认且 ≥11 张的 19 个已全部发用户核对。
"""
io.open(P, 'w', encoding='utf-8').write(s[:i] + NEW + s[j:])
s2 = io.open(P, encoding='utf-8').read()
print('行数 %d / 200，%.1f KB / 20 KB' % (len(s2.splitlines()),
                                        len(s2.encode('utf-8')) / 1024))
