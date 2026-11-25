# -*- coding: utf-8 -*-
"""生成 docs/当前状态.md —— 项目接手页。用 token 替换，避免 % 转义坑。"""
import io
import json
import os
import subprocess
import sys
from datetime import datetime

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
BA = json.load(io.open('data/tmp/before_after.json', encoding='utf-8'))

TPL = """# 当前状态（@DATE@）

> 唯一真值表：`data/truth_final.json` —— **total @TOTAL@**，@ROWS@
> 页面分布：@PAGES@
> 规矩：任何角色归属以这张表为准；所有脚本从它读，不另存副本。

## 一、识别能力（最新一次实测）

| 指标 | 值 |
|---|---|
| 覆盖（固定门限 sim>=0.908 & margin>=0.01） | **@COVER_A@ 张 / @PCT_A@%**（补锚前 @COVER_B@ 张 / @PCT_B@%） |
| 跨模型 2 票 + SigLIP 门限 | 942 张 / 27.6% |
| 留一召回（SigLIP） | 清凝 100% · 无限 90% · 老君 89% · 玄离 95% · 明王 100% |
| 无限 认出量 | 58 → **140 张**（新增 58 / 丢失 4 / 净 +54） |
| 已知天花板 | 老君↔无限互换 35 张（靠模型消解不了，只能人工） |
| 名单级 | 66 个具名角色里占 5 个 = 7.6%；按提及次数占 39.2% |
| **覆盖率瓶颈** | **只有 5 个角色**——想涨只能加角色，不是加锚点 |

## 二、这一轮做完的事

1. **仓库整理**：`.venv-cv` / `models` / `plan` / `probe` 进 `_trash`（累计 364 MB，可恢复）；
   文档死指针清扫 5 处真问题；在用脚本文档覆盖 0 遗漏、硬写 0 处
2. **覆盖率实测**：3414 张头图嵌入全部复用（不重算），三种模型对照 + 抽样目视验精度
3. **无限候选检索**（A 路 max-sim top30 / B 路 投票 top20）→ 用户逐张判定 → **36 条入表**
4. **p513 更正 + 全页判定** → 再 +5 条入表（193 → 233）
5. **轻量交付**：整表 JPEG 1.3 MB（原 5.2 MB）、分角色 5 张 PNG、zip

## 三、交付物

| 文件 | 内容 |
|---|---|
| `chars/真值表.md` / `.png` / `.jpg` | 真值表（@TOTAL@ 条） |
| `chars/真值表_分角色/*.png` + `.zip` | 分角色版（每角色一张表） |
| `docs/五角色识别覆盖率.md` | 覆盖率实测报告 |
| `docs/补锚效果对照.md` | 补锚前后同门限对照 |
| `docs/无限候选清单.md` / `docs/无限候选目视判定.md` | 候选与判定记录 |
| `docs/下一批角色候选种子.md` | 索灵 / 郑先生 / 王先生 / 李大夫 候选 |
| `docs/REPO.md` / `AGENTS.md` / `docs/PIPELINE.md` | 仓库规矩与流程 |
| `data/tmp/*.jpg` | 各轮接触印像（spotcheck / wuxian_candidates / next_chars_seeds / p513） |

## 四、待你决定（我不擅自动真值表）

1. **下一批 48 张候选**（索灵 / 郑先生 / 王先生 / 李大夫 各 12 张，图在 `data/tmp/next_chars_seeds.jpg`）
   —— 我的判断：郑先生最干净（p139/p234 同一个戴帽深发男人）；索灵组很噪；
   王先生 / 李大夫组基本是噪声（p196 / p195 的蓝发就是无限）。**以你为准。**
2. **索灵 = 明王？**（p400 同页，两边都是锚点页）
3. **周汝琦 / 老王 / 潘铁右 / 孙亚** 零候选 → 换种子思路还是先放着
4. 想涨覆盖率就继续加角色，顺序：索灵 → 郑先生 → 周汝琦 → 王先生 → 李大夫（各约 +1~2pp）

## 五、加一个角色的标准流程

1. **找种子**：名字 → 页（`data/tmp/ocr_words.json` 的 `where` 映射）→ 该页头图
   （`tools/scratch/next_char_seeds2.py`）
2. **出候选印像**给你逐张判定（**不要自己判**，B 路我判宽过 7/20）
3. **写入真值表**：参照 `tools/scratch/apply_user_labels.py` —— 写前备份、查重、查冲突、
   重算 `n / pages / page_count / total`
4. **重渲染**：`render_truth_md.py` → `render_truth_final.py` → `truth_light.py`
5. **重测**：`coverage_5chars_v3.py`（召回 + 覆盖）+ `compare_before_after.py`（同门限对照，
   **必须固定门限**，否则门限漂移会造出假涨）
6. **体检 + 记文档**：`closing_integrity.py`、`doc_link_check.py`（覆盖 0 遗漏、硬写 0 处）、
   `docs/FINDINGS.md` / `docs/补锚效果对照.md` 记结论

## 六、两条踩过的坑

- **门限会漂移**：锚点变强 → 门限 P10 跟着抬高 → 覆盖率看着涨其实没变。**对照必须固定门限。**
- **深蓝发 + 青瞳 ≠ 无限**：无限和清凝一系撞脸（我目测 B 路 18/20，实际 7/20）。
  可靠特征是**额前白色头带**；补锚点必须带白头带或棱角眉眼特写。

---

_生成于 @STAMP@_
"""

rep = {
    '@DATE@': datetime.now().strftime('%Y-%m-%d'),
    '@STAMP@': datetime.now().strftime('%Y-%m-%d %H:%M'),
    '@TOTAL@': str(T['total']),
    '@ROWS@': ' | '.join('%s %d' % (p, v['n']) for p, v in T['person'].items()),
    '@PAGES@': ' | '.join('%s %d 页' % (p, v['page_count']) for p, v in T['person'].items()),
    '@COVER_A@': str(BA['after']['cover']),
    '@PCT_A@': str(BA['after']['pct']),
    '@COVER_B@': str(BA['before']['cover']),
    '@PCT_B@': str(BA['before']['pct']),
}
out = TPL
for k, v in rep.items():
    out = out.replace(k, v)
io.open('docs/当前状态.md', 'w', encoding='utf-8').write(out)
print('写出 docs/当前状态.md（%d 行）' % len(out.splitlines()))

print('\n=== 完整体检 ===')
for s in ['tools/util/smoke_test.py', 'tools/util/doc_link_check.py',
          'tools/scratch/closing_integrity.py']:
    r = subprocess.run([sys.executable, s], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print('--', s, 'rc=%d' % r.returncode)
    for l in (r.stdout or '').splitlines():
        if any(k in l for k in ['结论', '一致', '没有文档说明', '命中', '=====', 'total=']):
            print('   ', l.strip())
