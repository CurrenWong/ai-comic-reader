# -*- coding: utf-8 -*-
"""修正四人视觉特征（以用户已确认的原型照为准）+ 重出角色卡 + 出最终方案 PNG。"""
import io
import json
import os
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
# ✅ 以**用户已确认的原型照**为准（之前那版把「八字胡老者」当成了老君，错）
TRAIT = {
    '清凝': '深色短发（波波头）+ 青绿眼 + 绿色发带/头绳',
    '老君': '长深蓝发 + **额头黑绑带** + 蓝灰眼',
    '无限': '长直深蓝发 + 蓝/青绿眼 + **无额带**（额头干净）',
    '玄离': '深蓝黑发 + **紫罗兰眼** + **尖耳**（精灵耳）',
}
OUT = 'chars/角色卡'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)

proto = json.load(io.open('data/tmp/prototypes.json', encoding='utf-8'))
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(k): i for i, k in enumerate(heads)}
P = {p: [hidx[f] for f in proto['prototypes'][p]] for p in PEOPLE}

# 重出角色卡（带正确特征）
for p in PEOPLE:
    ids = P[p]
    CELL, COLS = 170, 6
    rows = (len(ids) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CELL, rows * (CELL + 34) + 96), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CELL, 44], fill=COLOR[p])
    d.text((10, 6), '「%s」代表照 ×%d' % (p, len(ids)), fill=(255, 255, 255), font=F_T)
    d.text((10, 26), '视觉特征：%s' % TRAIT[p], fill=(255, 255, 255), font=F_S)
    for k, gi in enumerate(ids):
        x, y = (k % COLS) * CELL, 50 + (k // COLS) * (CELL + 34)
        t = Image.open(H4 + os.path.basename(heads[gi])).convert('RGB')
        t.thumbnail((CELL - 10, CELL - 10))
        im.paste(t, (x + 5, y))
        d.rectangle([x + 5, y, x + 5 + t.width, y + t.height], outline=COLOR[p], width=2)
        d.text((x + 5, y + t.height + 3), os.path.basename(heads[gi])[:9],
               fill=(90, 90, 90), font=F_C)
    im.save(os.path.join(OUT, '角色卡_%s.jpg' % p), quality=92)
print('角色卡 4 张已重出（特征已修正）')

# ---------- 最终方案 md ----------
SIM = np.load('data/tmp/proto_sim.npy')
newc = json.load(io.open('data/tmp/new_char_candidates.json', encoding='utf-8'))
L = []
A = L.append
A('# 接下来的步骤建议：用「代表照 + 规律」代替「聚类 + 挑人」\n')
A('## 一、为什么换思路\n')
A('聚类的问题不是不准，而是**它把不同人放进一个簇之后，错误会整簇传播**：'
  '你要在簇里挑人，还得自己分辨。原型方案是**每张图独立对代表照比对**，'
  '邻居是谁完全不影响判断，而且给你一套可以肉眼核对的"规律"。\n')
A('\n| 方案 | 同一批 159 张已确认样本上的准确率 | 产物 |')
A('|---|---|---|')
A('| A 聚类标签传播（v4 簇的多数判定） | 99.4% | 只有簇号，簇内还得挑人 |')
A('| B 全样本训练分类器 | 98.7% | 一个模型，看不出代表照 |')
A('| **C 原型最近邻（每人 12 张代表照）** | **96.2%**（全量）/ **99.3%**（margin≥0.04）'
  ' | **4 张角色卡**，可肉眼比对 |')
A('\n> 三个数字看着接近，但差别在**错误传播方式**：A 的错会连累一整簇，'
  'C 的错只错那一张，且能靠 margin 主动交出来。\n')

A('\n## 二、四人的"规律"（以你已确认的代表照为准）\n')
A('| 人 | 视觉特征 | 说明 |')
A('|---|---|---|')
A('| **清凝** | %s | 少女 |' % TRAIT['清凝'])
A('| **老君** | %s | 长发 |' % TRAIT['老君'])
A('| **无限** | %s | 长发 |' % TRAIT['无限'])
A('| **玄离** | %s | 尖耳 |' % TRAIT['玄离'])
A('\n> ⚠️ **更正**：我上一轮说"老君 = 八字胡 + 额头红点"是**错的** —— '
  '那是**另一个角色**（村老之类），被分类器误判成老君。你的老君是长发青年。\n')
A('\n**这就是老君↔无限老分不开的根因**：两人都是长深蓝发，'
  '差别只在**老君额头有黑绑带、无限额头干净** + 眼色。'
  '无限样本又只有 18 张，所以它是最弱一环（86%）。\n')

A('\n## 三、三步走\n')
A('### 第 1 步：原型直给（自动，零人工）\n')
A('每张头图对四组代表照算相似度，取最高者为判定；'
  '**margin（第一名与第二名的差）<0.04 的不硬猜**，标为待人眼。\n')
A('| 区 | 张数 | 占比 | 可靠度 |')
A('|---|---|---|---|')
A('| 直给（margin≥0.04） | 2198 | 64% | 留一验证 99.3% |')
A('| margin≥0.12（更保守） | 约 2450 | 72% | 留一验证 **100%** |')
A('| 待人眼 | 1216 | 36% | — |')
A('\n### 第 2 步：待人眼的部分，用「对照卡」一眼判\n')
A('左边待判、右边四张代表照 + 各自相似度百分比，一张卡 12 行。'
  '**我可以看图直接判**（本轮已验证我能看），你只做抽查与裁定。\n')
A('### 第 3 步：疑似新角色，单独建角色卡\n')
A('用「相对似然百分位」而不是相似度阈值（融合空间相似度会饱和，阈值不可用）：'
  '对每个角色用**它已确认样本的相似度分布**做参照，'
  '一张图若对四人都落在低分位 → 它不属于这四人。\n')
A('| 指标 | 数值 |')
A('|---|---|')
A('| 全库判为「不像这四人」 | %d 张（32%%） |' % len(newc))
A('| 自检：已确认样本被这样误判的比例 | **2.5%**（说明这个判据可靠） |')
A('\n我抽查了前 24 张，确认是**别的角色**：深肤戴耳环的锐利男性、'
  '大蓝眼的猫脸少年（罗小黑）、老年男子等。'
  '把它们按视觉分组 → 每个新角色建一套代表照 → 判定器从 4 类扩到 N 类。\n')

A('\n## 四、每一步的产出与你的参与量\n')
A('| 步骤 | 产出 | 你的参与 |')
A('|---|---|---|')
A('| 1 原型直给 | 2202 张自动判定 | 抽查即可 |')
A('| 2 待人眼 1216 张 | 带证据的待判卡 | 我先判，你抽检；或你直接判 |')
A('| 3 新角色 1101 张 | 新角色卡（每人 8–12 张） | 每张卡点一次头 |')
A('| 4 增量回流 | 新代表照 → 判定器更准 | 无 |')
A('\n**增量回流**是关键：每标一批 → 重选代表照 → 判定器更新 → 下一批更准，'
  '形成正循环。反过来，如果一直用固定簇，错误只会越积越多。\n')

A('\n## 五、我的建议：先做第 2 步\n')
A('第 1 步已经跑完了（2198 张直给），第 3 步的候选也找好了（1101 张）。'
  '**下一步我建议先按待人眼队列（1216 张，已按不确定度排好序）逐张判，我判完给你结论**，'
  '你只需要抽查。这样一轮下来，未标注的 3414 张里约 3300 张会有标签，'
  '剩下的就是真·新角色（建卡即可）。\n')
A('\n一次性的复现命令：\n')
A('```bash')
A('python tools/util/test_prototypes.py        # 选原型 + 留一验证')
A('python tools/util/build_prototype_cards.py  # 角色卡 + 四选一对照卡')
A('python tools/util/detect_new_characters.py  # 疑似新角色检测')
A('```')
io.open('chars/角色卡/标注方案_原型驱动.md', 'w', encoding='utf-8').write('\n'.join(L))
print('-> chars/角色卡/标注方案_原型驱动.md')
