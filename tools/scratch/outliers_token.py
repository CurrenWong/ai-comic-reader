# -*- coding: utf-8 -*-
"""簇内离群检测：把四人集合里「不像本人」的头挑出来，供人工剔除。

判据（对每个描述逐项检查）：
  · 发色 token 与该人主流发色不同
  · 描述关键词与该人高频词几乎无交集
"""
import io
import json
import os
import re
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of.setdefault(h['file'], h.get('desc') or '')

pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
COLOR = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '青', '粉']
TOK = ['短发', '长发', '卷发', '马尾', '髻', '刘海', '尖耳', '兽耳', '耳环', '耳饰',
       '红绳', '颈圈', '项链', '绷带', '发带', '头带', '额带', '胡须', '络腮胡',
       '铠甲', '长袍', '围裙', '头巾', '黑衣', '眼镜', '面罩', '大圆', '圆环', '水珠']


def tokens(d):
    return set(c for c in COLOR if c in d) | set(t for t in TOK if t in d)


out = {}
for person, fs in pf.items():
    ds = [desc_of.get(f, '') for f in fs]
    tk = [tokens(d) for d in ds]
    cnt = Counter()
    for t in tk:
        cnt.update(t)
    top = {k for k, _ in cnt.most_common(10)}
    dom_color = Counter(c for t in tk for c in t if c in COLOR).most_common(1)
    dom_color = dom_color[0][0] if dom_color else ''
    bad = []
    for f, d, t in zip(fs, ds, tk):
        ccol = [c for c in t if c in COLOR]
        reasons = []
        if ccol and dom_color and ccol[0] != dom_color:
            reasons.append('发色%s≠%s' % (ccol[0], dom_color))
        overlap = len(t & top)
        if overlap == 0:
            reasons.append('特征无交集')
        elif overlap <= 1 and len(t) <= 2:
            reasons.append('特征仅%d项' % overlap)
        if reasons:
            bad.append({'file': f, 'desc': d, 'why': '、'.join(reasons)})
    out[person] = bad
    print('%s：%d/%d 张疑似离群' % (person, len(bad), len(fs)))

json.dump(out, open('data/tmp/outliers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 出图
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 150
allrows = []
for person in ('老君', '无限', '玄离', '清凝'):
    for b in out.get(person, [])[:12]:
        allrows.append((person, b))
COLS = 8
rows = (len(allrows) + COLS - 1) // COLS
sheet = Image.new('RGB', (CELL * COLS, (CELL + 40) * rows), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (person, b) in enumerate(allrows):
    x = (i % COLS) * CELL
    y = (i // COLS) * (CELL + 40)
    if os.path.exists(b['file']):
        im = Image.open(b['file']).convert('RGB')
        im.thumbnail((CELL - 8, CELL - 8))
        sheet.paste(im, (x + 4, y + 4))
    d.text((x + 4, y + CELL - 4), person, fill=(200, 0, 0), font=font)
    d.text((x + 4, y + CELL + 12), b['why'][:22], fill=(110, 110, 110), font=font)
sheet.save('data/tmp/outliers.jpg', quality=92)
print('-> data/tmp/outliers.jpg（%d 张疑似）' % len(allrows))
