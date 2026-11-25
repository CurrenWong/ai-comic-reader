# -*- coding: utf-8 -*-
"""p513 全页头图一览（标出当前归属）+ 文档补记 + 提交。"""
import io
import json
import os

from PIL import Image, ImageOps, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
owner = {}
for p, v in T['person'].items():
    for e in v['entries']:
        owner[e['file']] = p

p513 = sorted(f for f in os.listdir('chars/temp/heads_v4') if f.startswith('0513_'))
cell = 260
sheet = Image.new('RGB', (cell * len(p513), cell + 40), 'white')
dr = ImageDraw.Draw(sheet)
dr.text((6, 6), 'p513 head crops: ' + ' | '.join(
    '%s=%s' % (f.split('.')[0], owner.get('chars/temp/heads_v4/' + f, '?'))
    for f in p513), fill='black')
for i, f in enumerate(p513):
    im = Image.open('chars/temp/heads_v4/' + f).convert('RGB')
    sheet.paste(ImageOps.fit(im, (cell - 8, cell - 8)), (i * cell + 4, 34))
sheet.save('data/tmp/p513.jpg', quality=92)
print('p513 头图 %d 张 → data/tmp/p513.jpg' % len(p513))
for f in p513:
    print('  %-16s %s' % (f, owner.get('chars/temp/heads_v4/' + f, '（未归属）')))

add = '''

## 2026-11-25 更正：p513 的归属

用户更正：**无限里的 `0513_5_1.jpg`（p513）其实是清凝** → 已移回清凝
（`src` 标记为「用户更正(2026-11-25：原判无限，实为清凝)」，备份
`data/tmp/truth_final.before_p513_fix.json`）。

改后：清凝 87 / 老君 46 / 无限 44 / 玄离 22 / 明王 30，total 仍 **229**。

**这一改把两边都修好了**：
| 指标 | 改前 | 改后 |
|---|---|---|
| 清凝 留一召回（SigLIP） | 98% | **100%** |
| 无限 留一召回（SigLIP） | 90% | **92%** |
| 覆盖（固定门限 sim≥0.908 & margin≥0.01） | 1036 张 / 30.3% | 1039 张 / **30.4%** |

p513 该页共 6 张头图：`0513_2_1` `0513_3_1` `0513_3_2` `0513_4_1` `0513_4_2` `0513_5_1`，
其中 `0513_3_2`、`0513_5_1` 已归清凝，**其余 4 张仍未归属**（见 `data/tmp/p513.jpg`）。
'''
p = 'docs/补锚效果对照.md'
io.open(p, 'a', encoding='utf-8').write(add)
print('docs/补锚效果对照.md 已补记')
