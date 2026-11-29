# -*- coding: utf-8 -*-
"""① 主要角色词频榜单 PNG ② 每个新角色名的"种子线索卡"（台词出现处对应的头图）
③ 方法文档 docs/角色标注流程.md
"""
import io
import json
import os
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/名字线索'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

loc = json.load(io.open('data/tmp/name_locations.json', encoding='utf-8'))
ocr = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))
word_top = dict(ocr['word_top'])
heads = os.listdir(H4)
by_panel = defaultdict(list)
for h in heads:
    p, pa, k = h[:-4].split('_')[:3]
    by_panel[(int(p), pa)].append(h)

# ---------- ① 榜单 ----------
ORDER = ['老君', '清凝', '狗哥', '明王', '无限', '玄离', '索灵', '郑先生', '李大夫',
         '炎帝', '老王', '小清凝', '李清凝']
rows = []
for nm in ORDER:
    L = loc.get(nm)
    if not L:
        continue
    cnt = word_top.get(nm, 0)
    rows.append((nm, cnt, L['n_pages'], len(L['panels']), L['n_panel_heads'],
                 L['n_heads']))
W, H = 1240, 70 + 34 * (len(rows) + 2)
im = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 46], fill=(20, 60, 90))
d.text((12, 8), '主要角色词频榜（来自 OCR 台词，1028 页 / 8332 行 / 54097 字）',
       fill=(255, 255, 255), font=F_T)
d.text((12, 26), '次数 = 台词里出现次数；命中格 = 该名字出现的画格数；关联头图 = 那些画格里的头图数',
       fill=(205, 230, 245), font=F_S)
y = 56
d.text((12, y), '名字      台词次数  提到页数  命中画格  关联头图', fill=(20, 60, 90),
       font=F_C)
y += 30
for nm, cnt, npg, npan, nph, nh in rows:
    known = nm in ('老君', '清凝', '无限', '玄离')
    d.text((12, y), '%-8s %6d   %6d   %6d   %6d%s'
           % (nm, cnt, npg, npan, nph, '   ← 已标注' if known else '   ← 待标注'),
           fill=(40, 110, 60) if known else (170, 40, 40), font=F_C)
    y += 34
im.save(os.path.join(OUT, '主要角色词频榜.jpg'), quality=92)
print('-> %s/主要角色词频榜.jpg' % OUT)

# ---------- ② 种子线索卡 ----------
TARGETS = [('狗哥', 63), ('明王', 28), ('索灵', 12), ('郑先生', 10), ('李大夫', 8),
           ('炎帝', 9), ('老王', 5)]
for nm, _ in TARGETS:
    L = loc.get(nm)
    if not L:
        continue
    files = []
    for page, pid in L['panels']:
        for h in by_panel.get((page, pid), []):
            files.append((page, pid, h))
    seen = set()
    uniq = []
    for page, pid, h in files:
        if h not in seen:
            seen.add(h)
            uniq.append((page, pid, h))
    page_set = sorted({p for p, _, _ in uniq})
    if not uniq:
        print('  %s：没有命中头图' % nm)
        continue
    COLS, ROWS_N, CW, CH = 12, 6, 130, 152
    PER = COLS * ROWS_N
    for i in range(0, len(uniq), PER):
        chunk = uniq[i:i + PER]
        rows_n = (len(chunk) + COLS - 1) // COLS
        im = Image.new('RGB', (COLS * CW, rows_n * (CH + 18) + 58), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, COLS * CW, 44], fill=(90, 30, 70))
        d.text((8, 5), '「%s」种子线索 第 %d 页 ｜ 台词出现处对应的头图 %d 张（共 %d）'
               % (nm, i // PER + 1, len(chunk), len(uniq)),
               fill=(255, 255, 255), font=F_T)
        d.text((8, 27), '台词里提到「%s」的画格：第 %s 页 ｜ ⚠ 提到≠画的就是他，'
               '请挑出真正属于他的' % (nm, ','.join(str(x) for x in page_set[:12])),
               fill=(245, 215, 235), font=F_C)
        for j, (page, pid, h) in enumerate(chunk):
            x, y = (j % COLS) * CW, 58 + (j // COLS) * (CH + 18)
            t = Image.open(H4 + h).convert('RGB')
            t.thumbnail((CW - 6, CH - 6))
            im.paste(t, (x + 3, y + 1))
            d.rectangle([x + 3, y + 1, x + 3 + t.width, y + 1 + t.height],
                        outline=(90, 30, 70), width=1)
            d.text((x + 3, y + CH - 2), 'p%s格%s' % (page, pid), fill=(70, 70, 70),
                   font=F_C)
        im.save(os.path.join(OUT, '%s_种子线索_第%d页.jpg' % (nm, i // PER + 1)),
                quality=88)
    print('  %s：命中头图 %d 张 → %s/%s_种子线索_第*.jpg'
          % (nm, len(uniq), OUT, nm))

# ---------- ③ 方法文档 ----------
DOC = """# 角色标注方法（当前可用流程）

> 结论先行：**这个数据集上"自动分组未知角色"做不到**（原因见下），
> 所以流程是：**台词词频找线索 → 人工圈种子 → 监督扩样 → 回流**。
> 已入表 5 个角色（清凝/老君/无限/玄离/明王）的判定：5 类留一 1-NN **98.9%**
> （明王 30/30 自洽；详见 `docs/FINDINGS.md` 2026-11-25 那节），可以直接用。

## 一、为什么不能靠聚类分未知角色

| 空间 | 同人相似度 p05 | 异人相似度 p95 | 能否分开 |
|---|---|---|---|
| SigLIP-B | 0.786 | 0.900 | ✗ 重叠 |
| EVA02（动漫专用） | 0.391 | 0.540 | ✗ 重叠 |
| 两者融合 | 1.235 | 1.414 | ✗ 重叠 |

- 融合空间里，**18% 的"不同人"配对比最弱的"同人"配对还像** → 任何阈值都切不开。
- 四个主角的组内相似度在 10/24/53/79 张抽样下都稳定在 **1.42–1.43**（公平参考）；
  而未知池里任何属性假设组只有 1.08–1.23 → 那些组确实**混着几个人**。
- 试过并失败的：SigLIP 聚类、HDBSCAN、簇级相似度分组、无监督降维、
  密度峰值 + 贪心去重（24 个模式仅 2 个够内聚）、属性分层（11 个假设全散）。

## 二、可用的三个部件

| 部件 | 用什么 | 留一验证 | 作用 |
|---|---|---|---|
| 判定 | SigLIP-B ⊕ EVA02 融合 + 逻辑回归 | 4 类 **98.7%** → 5 类留一 **98.9%** | 这张图是谁（当前 5 人） |
| 路由 | 原型最近邻的 margin | ≥0.12 → 100%；≥0.04 → 99.3% | 哪些图要人看 |
| 证据 | Danbooru 标签后验 | 额带→老君 0.46、紫眼→玄离 0.17 | 凭什么这么判 |

注意事项：
- **分类器的置信度不能当弃权信号**（159 张里 138 张 ≥0.95，判错时也很自信）；
- **`colored_skin` 标签在本作不可用**（老君 0.55 / 清凝 0.67 / 玄离 0.78 都高）；
- **种子留一准确率高 ≠ 这组是同一人**（混人的组也能拿 99%）；
  判混要看**特征分布是否双峰**（例：某模式 73 张里胡须 ≥0.5 有 41 张、<0.2 有 28 张 → 混人）。

## 三、用 OCR 台词词频找"下一个该标谁"

数据：`data/ocr.jsonl`（1028 页、933 页有字、8332 行、54097 字）。

方法：
1. jieba 分词 + 词性标注，取 `nr/nz`（人名/专名）；
2. 2–3 字 n-gram 兜底（排除常用词），能捞出昵称（如"狗哥"）；
3. 把名字映射到**画格**（`data/panels.jsonl` 的 dialogue / page_summary），
   再把画格映射到**头图**（文件名 = 页_格_序号）→ 得到"该角色的候选头图"。

词频榜（前几名）：老君 117 / 清凝 104 / **狗哥 45** / 蓝溪镇 43（地名）/
**明王 19** / 玄离 16 / 小清凝 12 / **索灵 10** / **郑先生 9** / **李大夫 6** /
**炎帝 6** / 老王 5。

⚠️ **提到 ≠ 画的就是他**（可能只是别人在讨论他），所以线索卡只作**找种子的入口**。

## 四、圈人 → 监督扩样（已验证）

工具：`python tools/util/add_character.py --name X --seed-file <逗号分隔清单>`
（也支持 `--files a.jpg,b.jpg` 和 `--from-mode 3 --n 12` 试跑）

模拟验证（只给 10 张种子，其余藏起来）：

| 目标 | 找回本人其余图 | 误伤其他三人 | 未知池扩样 |
|---|---|---|---|
| 清凝（83） | 98.4% | 0.0% | 401 |
| 老君（40） | 97.8% | 0.0% | 34 |
| 无限（14） | 87.5% | 0.0% | 87 |
| 玄离（22） | 98.6% | 0.0% | 61 |

操作点：加**背景负类 60 张**（未知池里最不像种子的）+ `class_weight='balanced'`
→ 召回 99.7%、误伤 0%、过冲明显收敛。

每轮产出：`chars/新角色/<名字>_候选_第N页.jpg`（按置信度排序，72/页）
+ `data/char_ext/<名字>.json`（种子/候选/自检）。自检含：
① 种子留一 ② 对已入表角色的误伤率。

## 五、标准操作顺序

1. **看词频榜**（跑 `python tools/util/name_clues.py` 生成 `chars/名字线索/主要角色词频榜.jpg`，
   数据源 `data/tmp/ocr_words.json`）选下一个要标的角色；
   > 注：`chars/名字线索/` 的成品图在 2026-11-25 整理时移入 `_trash/2026-11-25/chars_expired/`，
   > 需要时重跑本脚本即可重建。
2. **开对应线索卡**（`chars/名字线索/<名字>_种子线索_第N页.jpg`）挑出真正属于他的图；
3. 跑 `add_character.py` → 出候选卡；
4. 在候选卡上剔掉不属于他的 → 再跑一轮（收敛 2–3 轮）；
5. 定稿后并入真值表，四分类器升级为 N 分类器。

有参考图时也可以走参考图路线（先自检，见 `panel_match.py`）：
`panel_match.py <参考图>` → 与全库 4274 画格做原图匹配（>0.95 才是漫画原格），
再用 `ref_search.py <参考图> [角色名]` 出全库相似度排序候选。

## 六、相关文件

| 用途 | 路径 |
|---|---|
| 真值表（当前 5 人：清凝/老君/无限/玄离/明王；条数以文件 `total` 为准） | `data/truth_final.json` |
| 人物卡（别名、台词频次、标注状态） | `data/characters.json` |
| 头图 | `chars/temp/heads_v4/`（3414 张） |
| 全库特征 | `data/tmp/emb_siglipbasepatch16224.npy`、`data/tmp/emb_eva02_r224.npy` |
| 标签后验 | `data/tmp/tag_prob_r224.npy`（3414×10861） |
| 未知池（不似已入表角色） | `data/tmp/new_char_candidates.json`（1101 张） |
| 名字出现页/画格 | `data/tmp/name_locations.json`、`name_locations_ocr.json` |
| 扩样工具 | `tools/util/add_character.py` |
| 参考图检索 | `tools/util/panel_match.py`、`tools/util/ref_search.py` |

**已移走的旧路径**（需要时从 `_trash/2026-11-25/` 取回，或重跑脚本重建）：
`chars/名字线索/`、`chars/未知池排序/`、`chars/未知角色候选/`、`data/tmp/labeled_with_evidence.json`。

"""
io.open('docs/角色标注流程.md', 'w', encoding='utf-8').write(DOC)
print('\n-> docs/角色标注流程.md')
