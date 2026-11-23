# -*- coding: utf-8 -*-
"""更新 MEMORY.md：加「报告发 PNG」偏好 + 有监督方法成功；并压回 200 行内。"""
import io

P = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(P, encoding='utf-8').read()

# 1) 交付物行 + PNG 偏好
old1 = ('- **唯一头图目录 = `chars/temp/heads_v4/`**（3414 张 `PAGE_PANEL_HEAD.jpg`）。旧目录与\n'
        '  `_trash/` 均已清除。交付物：`chars/真值表.md/.png`、`chars/头图分族统计.md/.png`、\n'
        '  `chars/头图SigLIP聚类.md`、`chars/头图聚类/`（拼图 + `清单.md`）。')
new1 = ('- **唯一头图目录 = `chars/temp/heads_v4/`**（3414 张 `PAGE_PANEL_HEAD.jpg`）。旧目录与\n'
        '  `_trash/` 均已清除。\n'
        '- **交付偏好：给用户的报告一律渲染成 PNG 再发，不要发 .md**（用户明确要求）。\n'
        '  命令 `python tools/util/md2png.py --all`，输出到 md 同级的 `png/` 子目录\n'
        '  （放旁边会与图表版 PNG 撞名）。用系统 Edge/Chrome 整页截图 + 128 色量化。')
if old1 in s:
    s = s.replace(old1, new1)
    print('已加 PNG 偏好')

# 2) 红线条目：补第五种失败 + 有监督成功
old2 = ('  **身份只能人眼看图。** 判据「白带→无限、黑带→老君」已作废（老君白带 7 > 无限 1）。')
new2 = ('  ⑤无监督降维（11 种全变差，保距的随机投影也只有 0.106）。判据「白带→无限、黑带→老君」\n'
        '  已作废（老君白带 7 > 无限 1）。\n'
        '- **✅ 唯一通过验证的自动方法 = 有监督归属**（`tools/util/supervised_attr.py`）：\n'
        '  逐张留一逻辑回归 97.5%（类中心 94.3%）、老君 90%→100%；**逐簇留一 4/4 复现用户\n'
        '  人眼答案**；LDA 降到 3 维仍 96.9%（无监督 PCA-32 则毁掉聚类）→ 降维错在"无监督"。\n'
        '  用法：**只排优先级**，票型占比 <60% 不可信（1346 仅 8:7 险胜），最终仍人眼定。')
if old2 in s:
    s = s.replace(old2, new2)
    print('已加有监督结论')

# 3) 压缩：文本层那条并成一行
old3 = ('- **VLM 描述会不准**（`heads_full.jsonl` 的 desc）：与用户标注冲突**一律以用户为准**，\n'
        '  不许拿描述质疑用户。**本机模型无法看图**（多模态被剥离）；但文本层可读剧情：\n'
        '  `panels.jsonl`(1027页摘要)、`pages.vlm.jsonl`(1017页/4274格)、`ocr.jsonl`(277页)。')
new3 = ('- **VLM 描述会不准**：与用户标注冲突**一律以用户为准**。**本机模型无法看图**；\n'
        '  文本层可读剧情：`panels.jsonl`(1027页摘要)、`pages.vlm.jsonl`(1017页/4274格)。')
if old3 in s:
    s = s.replace(old3, new3)
    print('已压缩文本层条')

io.open(P, 'w', encoding='utf-8').write(s)
s2 = io.open(P, encoding='utf-8').read()
print('行数 %d / 200，%.1f KB / 20 KB' % (len(s2.splitlines()),
                                        len(s2.encode('utf-8')) / 1024))
