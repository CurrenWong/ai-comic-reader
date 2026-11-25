# -*- coding: utf-8 -*-
"""下一批角色的候选种子：名字出现位置 → 定位到页 → 该页头图 → 接触印像（供用户挑）。

目标角色（按 OCR 词频）：索灵、郑先生、周汝琦、王先生、李大夫
只读：不改真值表，只出候选。
"""
import io
import json
import os
import re
from collections import defaultdict

from PIL import Image, ImageOps, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')
TARGETS = ['索灵', '郑先生', '周汝琦', '王先生', '李大夫', '老王', '潘铁右', '孙亚']

# ---------- 1. 从 OCR 找名字出现的页 ----------
hits = defaultdict(set)
ctx = defaultdict(list)
try:
    for line in io.open('data/ocr.jsonl', encoding='utf-8'):
        rec = json.loads(line)
        pg = rec.get('page') or rec.get('page_no') or rec.get('p')
        if pg is None:
            continue
        for ln in rec.get('lines', []):
            for name in TARGETS:
                if name in ln:
                    hits[name].add(int(pg))
                    if len(ctx[name]) < 8:
                        ctx[name].append('p%s: %s' % (pg, ln[:60]))
except Exception as e:
    print('ocr.jsonl 读取异常：%s' % e)
print('OCR 命中页数：')
for n in TARGETS:
    print('  %-6s %2d 页 %s' % (n, len(hits[n]), sorted(hits[n])[:12]))

# ---------- 2. 页 → 头图 ----------
heads_by_page = defaultdict(list)
for f in os.listdir('chars/temp/heads_v4'):
    if f.lower().endswith(('.jpg', '.jpeg', '.png')):
        try:
            pg = int(f.split('_')[0])
        except ValueError:
            continue
        heads_by_page[pg].append(f)

# ---------- 3. 每角色挑头图 ----------
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
known = {}
for p, v in T['person'].items():
    for e in v['entries']:
        known[e['file']] = p
excluded = set()
for x in T.get('excluded_by_user', []):
    excluded.add(x['file'] if isinstance(x, dict) else x)

rows = []
for name in TARGETS:
    cands = []
    for pg in sorted(hits[name]):
        for f in sorted(heads_by_page.get(pg, [])):
            path = 'chars/temp/heads_v4/' + f
            if path in known or path in excluded:
                continue
            cands.append((pg, path))
    # 去重并限 12 张
    seen, pick = set(), []
    for pg, path in cands:
        if path in seen:
            continue
        seen.add(path)
        pick.append((pg, path))
        if len(pick) >= 12:
            break
    rows.append((name, pick))
    print('%s：候选头图 %d 张（来自 %d 个命中页）' % (name, len(pick), len(hits[name])))

# ---------- 4. 接触印像：每角色 2 行 × 6 列 ----------
cols, cell = 6, 140
sheet = Image.new('RGB', (cols * cell, len(rows) * 2 * (cell + 20)), 'white')
dr = ImageDraw.Draw(sheet)
manifest = []
for r, (name, pick) in enumerate(rows):
    dr.text((6, r * 2 * (cell + 20) + 4), '%s  (row%d)' % (name.encode('ascii', 'replace')
        .decode(), r + 1), fill='black')
    for k, (pg, path) in enumerate(pick[:12]):
        rr = r * 2 + (k // cols)
        cc = k % cols
        y = 20 + rr * (cell + 20)
        try:
            im = Image.open(path).convert('RGB')
            sheet.paste(ImageOps.fit(im, (cell - 6, cell - 6)), (cc * cell + 3, y))
        except Exception:
            dr.text((cc * cell + 8, y + 50), 'ERR', fill='red')
        dr.text((cc * cell + 4, y + cell - 4), 'p%s' % pg, fill='black')
        manifest.append({'name': name, 'file': path, 'page': pg})
sheet.save('data/tmp/next_chars_seeds.jpg', quality=90)
json.dump({'hits': {k: sorted(v) for k, v in hits.items()},
           'candidates': manifest},
          io.open('data/tmp/next_chars_seeds.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------- 5. 清单 ----------
md = ['# 下一批角色候选种子（2026-11-25，名字定位 → 头图）', '',
      '方法：OCR 里找名字出现的**页** → 取该页所有头图（已排除真值表内五人）→ 供人工挑。',
      '接触印像：`data/tmp/next_chars_seeds.jpg`（第 1 行=索灵，第 2 行=郑先生，依此类推，每角色 12 张上限）',
      '', '## 命中页与候选', '']
for name, pick in rows:
    md.append('### %s —— 命中 %d 页，候选 %d 张' % (name, len(hits[name]), len(pick)))
    md.append('- 命中页：%s' % (sorted(hits[name]) or '无'))
    if pick:
        md.append('- 候选：%s' % '、'.join('%s(p%s)' % (os.path.basename(p), pg)
                                        for pg, p in pick))
    if ctx[name]:
        md.append('- 台词上下文：')
        for c in ctx[name][:5]:
            md.append('  - %s' % c)
    md.append('')
io.open('docs/下一批角色候选种子.md', 'w', encoding='utf-8').write('\n'.join(md))
print('\n印像：data/tmp/next_chars_seeds.jpg')
print('清单：docs/下一批角色候选种子.md')
