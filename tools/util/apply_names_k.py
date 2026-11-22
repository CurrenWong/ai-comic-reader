# -*- coding: utf-8 -*-
"""写入用户命名（新 K 簇体系），并生成档案与拼图。

命名：
  玄离 = K06（剔除 2 张实为清凝的蓝眼图）
  清凝 = K02 + K07（并入上面 2 张）
  老君 = K09 + K10 + K17 + K20
  K16  = 未知
"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

cl = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}

# K06 中描述含「蓝瞳」且无「尖耳」的两张
k06 = cl['K06']
move = [k06['files'][i] for i, d in enumerate(k06['descs'])
        if '蓝瞳' in d and '尖耳' not in d]
print('K06 → 清凝 的图：', [os.path.basename(f) for f in move])

NAMES = {
    '玄离': {'clusters': ['K06'], 'exclude': move},
    '清凝': {'clusters': ['K02', 'K07'], 'include': move},
    '老君': {'clusters': ['K09', 'K10', 'K17', 'K20'], 'exclude': []},
}
json.dump(NAMES, open('data/names_k.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 汇总每人的图与页
people = {}
for name, v in NAMES.items():
    files, pages = [], set()
    for cid in v['clusters']:
        c = cl.get(cid)
        if not c:
            continue
        for f, p in zip(c['files'], [None] * len(c['files'])):
            if f not in files:
                files.append(f)
        pages |= set(c['pages'])
    for f in v.get('include', []):
        if f not in files:
            files.append(f)
    files = [f for f in files if f not in set(v.get('exclude', []))]
    people[name] = {'files': files, 'pages': sorted(pages)}

print('\n汇总：')
for n, v in people.items():
    print('  %s：%d 张图，%d 页' % (n, len(v['files']), len(v['pages'])))

# 拼图（每人一行，最多 10 张）
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
except Exception:
    font = ImageFont.load_default()

CELL = 130
W = CELL * 10
H = (CELL + 28) * len(people)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for n, v in people.items():
    d.text((5, y + 3), '%s  %d 张 / %d 页' % (n, len(v['files']), len(v['pages'])),
           fill=(20, 20, 20), font=font)
    for i, f in enumerate(v['files'][:10]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 24))
    y += CELL + 28
sheet.save('data/tmp/named_people.jpg', quality=92)
print('\n-> data/tmp/named_people.jpg')

# 文本档案
lines = ['# 人物（新切头体系 · 已命名）', '',
         '> 基于 YOLO+VLM 校验出的 999 个干净头聚类，人工命名。', '']
for n, v in people.items():
    lines.append('## %s' % n)
    lines.append('')
    lines.append('- 头图 **%d 张**，覆盖 **%d 页**' % (len(v['files']), len(v['pages'])))
    lines.append('- 页号：%s' % '、'.join('p%d' % p for p in v['pages'][:40]))
    lines.append('')
    lines.append('![%s](%s)' % (n, v['files'][0]) if v['files'] else '')
    lines.append('')
io.open('chars/人物_新体系.md', 'w', encoding='utf-8').write('\n'.join(lines))
print('-> chars/人物_新体系.md')
