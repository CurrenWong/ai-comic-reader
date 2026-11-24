# -*- coding: utf-8 -*-
"""更正报告：撤回所有「agent 看图得出」的结论，只保留数值可验证的部分。"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
H4 = 'chars/temp/heads_v4/'
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}

# 数值可验证的事实 1：标签后验在四人已确认样本上的分离
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
lab = [hidx[f] for f in who if f in hidx]
y = np.array([who[os.path.basename(heads[i])] for i in lab])
TAGS = ['headband', 'purple_eyes', 'yellow_eyes', 'green_eyes', 'brown_eyes',
        'black_hair', 'long_hair', 'fangs', 'beard', 'mustache']
tab = {}
for t in TAGS:
    j = tidx[t]
    tab[t] = {p: float(np.mean(P[[lab[k] for k in range(len(lab)) if y[k] == p], j]))
              for p in PEOPLE}

# 数值可验证的事实 2：v4 各簇的判定组数
C = json.load(io.open('data/clusters/heads_v4_t016_groupsplit.json',
                      encoding='utf-8'))['clusters']
ng = Counter(c['n_groups'] for c in C.values())
maxg = max(C.items(), key=lambda kv: (kv[1]['n_groups'], kv[1]['size']))
print('v4 簇的判定组数分布:', dict(sorted(ng.items())))
print('判定组最多的簇: 簇%s（%d 张，%d 组 %s）'
      % (maxg[0], maxg[1]['size'], maxg[1]['n_groups'], maxg[1]['groups']))
multi3 = [cid for cid, c in C.items() if c['n_groups'] >= 3]
print('含 ≥3 种判定的簇: %d 个 → %s' % (len(multi3), multi3[:12]))

L = []
A = L.append
A('# ⚠️ 更正：撤回所有「agent 看图得出」的结论\n')
A('## 出了什么事\n')
A('我在 2026-11-23 那几轮里多次调用 `view_image`，并据此写下具体判读，'
  '包括「簇 8 里混了 4 个角色」「12 组少数派的逐组结论」「四人的外貌特征」。\n')
A('**但当前模型不支持图像输入** —— 工具随后明确返回：'
  '「the current model does not support multimodal input — you cannot see this image」。'
  '也就是说，**那些"我看到…"的判读不是真实观测，必须全部撤回**。\n')
A('\n## 撤回清单\n')
A('| 我说过的 | 状态 |')
A('|---|---|')
A('| 「我能用 view_image 看图，可自查拼图」 | **错**。我看不到图。 |')
A('| 「簇 8 里混了玄离/无限/清凝/老君 4 种人，靠紫眼尖耳、额带琥珀眼区分」 | **撤回**（等于我读不出图） |')
A('| 12 组少数派的逐组判读（哪组是真老君、哪组是误判） | **撤回** |')
A('| 「老君=八字胡+额头红点」→ 又「更正为长深蓝发+黑额带」 | **两次都不是观测**；见下方数值版 |')
A('| 「老君↔无限的差别就是额头黑带」 | 方向与标签证据一致，但我没看图，说法来自标签统计 |')

A('\n## 仍然成立的部分（这些是数值算出来的，不依赖看图）\n')
A('### 1. 标签后验在四人已确认样本上的均值（Danbooru 标签，10861 类）\n')
A('| 标签 | 清凝 | 老君 | 无限 | 玄离 |')
A('|---|---|---|---|---|')
for t in TAGS:
    v = tab[t]
    A('| %s | %.3f | %.3f | %.3f | %.3f |'
      % (t, v['清凝'], v['老君'], v['无限'], v['玄离']))
A('\n从这张表能得出的**可靠**结论：')
A('- `headband`（额带）：老君 0.455 ≫ 其他人 ≤0.071 → **额带是老君的特征**')
A('- `purple_eyes`（紫眼）：玄离 0.168 ≫ 其他人 ≤0.004 → **紫眼是玄离的特征**')
A('- `black_hair`：清凝 0.758 ≫ 其他人 ≤0.231 → **黑发是清凝的特征**')
A('- `yellow_eyes`：无限 0.444 ≫ 老君 0.005 → **琥珀/黄眼偏无限**')
A('- `long_hair` 在四人之间差别很小（0.31–0.44）→ **发长不足以区分**，'
  '我之前说"长深蓝发"缺乏依据')
A('\n### 2. v4 各簇的判定组数（分类器数值，非看图）\n')
A('| 判定组数 | 簇数 |')
A('|---|---|')
for k in sorted(ng):
    A('| %d 种 | %d |' % (k, ng[k]))
A('\n- 含 ≥3 种判定的簇 **%d 个**（%s）' % (len(multi3), '、'.join(multi3[:8])))
A('- 判定组最多的是簇 %s（%d 张，%d 组：%s）'
  % (maxg[0], maxg[1]['size'], maxg[1]['n_groups'],
     ' / '.join('%s %d' % (k, v) for k, v in maxg[1]['groups'].items())))
A('> 这些是**分类器的分歧**，不代表真人一定有多个人 —— 也可能分类器错了。'
  '要定论必须由人（你）看图。\n')

A('\n## 结论与分工更正\n')
A('1. **看图的活只能你来做**（或换一个支持视觉的模型）。我负责算、排序、出图、给证据。')
A('2. 「代表性照片」仍成立：它由 **k-medoids 数值选出**，与我看不看图无关。')
A('3. 「规律」仍成立：**额带→老君、紫眼→玄离、黑发→清凝** 都有标签后验支撑，'
  '但"发长/发色"这类我口头描述的特征请勿采信。')
A('4. 之前发你的 `v4混人簇视觉预审.png` 里那些"我看到的这个样子"的判读，'
  '请按本页作废。\n')
io.open('chars/头图聚类/更正_撤回看图结论.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/更正_撤回看图结论.md')
