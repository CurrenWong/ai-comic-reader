# -*- coding: utf-8 -*-
"""用 ensemble 口径的全库判定，产出解读真正要用的三样：
   ① 每个角色的出场页清单（确认页 / 模型新增页）
   ② 同框关系（两两共享页数）
   ③ 新认出头图画廊（每角色按 z 取前 N，不含真值表里已确认的）
输出：docs/五人出场页清单.html → PNG ｜ data/tmp/gallery5/<角色>.jpg
"""
import io
import json
import os
from collections import Counter, defaultdict

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/gallery5'
os.makedirs(OUT, exist_ok=True)
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CH = ['清凝', '老君', '无限', '玄离', '明王', '未知角色']

# 头文件 → (page, panel)
hp = {}
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    for h in r.get('heads') or []:
        hp[h['file']] = (r['page'], r['panel'])
# ensemble 判定
ENS = {}
for l in io.open('data/tmp/id_ens.jsonl', encoding='utf-8'):
    r = json.loads(l)
    ENS[r['file']] = r

conf_pages = defaultdict(set)      # 真值表（已确认）的页
model_pages = defaultdict(set)     # 模型新判定的页
new_heads = defaultdict(list)
for c in CH:
    for f in [e['file'] for e in T['person'][c]['entries']]:
        if f in hp:
            conf_pages[c].add(hp[f][0])
for f, r in ENS.items():
    if r.get('decision') == 'known':
        c = r['char']
        pg = hp.get(f, (r.get('page'), None))[0]
        if f in ident:
            continue
        model_pages[c].add(pg)
        new_heads[c].append((r.get('score') or 0, f, pg))
for c in CH:
    new_heads[c].sort(reverse=True)

print('%-6s %-8s %-8s %-8s %s' % ('角色', '确认页', '模型新增页', '合计页', '模型新认出头数'))
for c in CH:
    u = conf_pages[c] | model_pages[c]
    print('%-6s %-8d %-8d %-8d %d' % (c, len(conf_pages[c]),
                                      len(model_pages[c] - conf_pages[c]), len(u),
                                      len(new_heads[c])))

# ---------- ② 同框 ----------
allp = {c: conf_pages[c] | model_pages[c] for c in CH}
co = {}
for i, a in enumerate(CH):
    for b in CH[i + 1:]:
        co[(a, b)] = len(allp[a] & allp[b])
print('\n同框（共享页数）前三：%s'
      % sorted(((v, k) for k, v in co.items()), reverse=True)[:3])

# ---------- ③ 画廊 ----------
def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


gals = []
for c in CH:
    lst = new_heads[c][:30]
    if not lst:
        continue
    cols, cell, pad = 10, 150, 6
    rows = (len(lst) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (cell + pad) + 16, rows * (cell + 32) + 56), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((12, 10), '%s：模型新认出（前 %d / 共 %d，按 ensemble z 降序）'
           % (c, len(lst), len(new_heads[c])), font=font(26, True), fill='black')
    d.text((12, 38), '这些**未经你确认**，只作候选；绿框 = z ≥ 门限+1（更可信）',
           font=font(16), fill=(150, 40, 40))
    for i, (sc, f, pg) in enumerate(lst):
        r0, cc = divmod(i, cols)
        ox, oy = 12 + cc * (cell + pad), 56 + r0 * (cell + 32)
        try:
            im = Image.open(f).convert('RGB')
            s = cell / max(im.size)
            sheet.paste(im.resize((max(1, int(im.size[0] * s)),
                                   max(1, int(im.size[1] * s)))), (ox, oy))
        except Exception:
            continue
        col = (20, 130, 70) if sc >= 2.5 else (120, 130, 145)
        d.rectangle([ox - 1, oy - 1, ox + cell, oy + cell], outline=col, width=2)
        d.text((ox, oy + cell + 2), '%.1f p%d' % (sc, pg), font=font(14, True), fill=col)
    p = os.path.join(OUT, '%s.jpg' % c)
    sheet.save(p, quality=86)
    gals.append(p)
    print('  -> %s %s' % (p, sheet.size))

md = ['# 五人出场页清单（ensemble 口径，全库）', '',
      '> 来源：模型 ensemble 判定 `data/tmp/id_ens.jsonl`（3388 头）+ 真值表已确认条目。',
      '> **「模型新增页」未经你确认**，只作候选；确认后才会进真值表。', '',
      '| 角色 | 确认页 | 模型新增页 | 合计页 | 模型新认出头数 |', '|---|---|---|---|---|',
      '| **合计** | | | | |']
for c in CH:
    md.insert(7, '| %s | %d | %d | **%d** | %d |'
              % (c, len(conf_pages[c]), len(model_pages[c] - conf_pages[c]),
                 len(allp[c]), len(new_heads[c])))
md += ['', '## 同框（共享页数）', '', '| 角色对 | 共享页数 |', '|---|---|']
for k, v in sorted(co.items(), key=lambda t: -t[1])[:12]:
    md.append('| %s × %s | %d |' % (k[0], k[1], v))
md += ['', '## 新认出头图画廊', '']
for p in gals:
    md.append('- `%s`' % p)
io.open('docs/五人出场页清单.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
json.dump({'conf': {c: sorted(conf_pages[c]) for c in CH},
           'model': {c: sorted(model_pages[c]) for c in CH},
           'co': {'%s×%s' % k: v for k, v in co.items()}},
          io.open('data/tmp/pages5.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n-> docs/五人出场页清单.md ｜ data/tmp/pages5.json')
