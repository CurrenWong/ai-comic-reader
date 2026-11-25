# -*- coding: utf-8 -*-
"""诊断 OCR 数据结构 + 用 where 映射定位下一批角色的候选页/头图。"""
import io
import json
import os
from collections import defaultdict

from PIL import Image, ImageOps, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')

# ---- 诊断 ----
line = next(iter(io.open('data/ocr.jsonl', encoding='utf-8')))
rec = json.loads(line)
print('ocr.jsonl 首条 keys:', list(rec))
for k, v in rec.items():
    print('   %-12s %s' % (k, str(v)[:120]))

ow = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))
print('\nocr_words keys:', list(ow))
where = ow.get('where', {})
print('where 样本(你们):', str(where.get('你们'))[:80])
print('where 里 索灵:', where.get('索灵'))

TARGETS = ['索灵', '郑先生', '周汝琦', '王先生', '李大夫', '老王', '潘铁右', '孙亚']
hits = {}
for n in TARGETS:
    pgs = where.get(n)
    if not pgs:
        continue
    if isinstance(pgs, dict):
        pgs = list(pgs.keys())
    hits[n] = sorted(set(int(p) for p in pgs if str(p).isdigit()))
print('\n命中页：')
for n in TARGETS:
    print('  %-6s %2d 页 %s' % (n, len(hits.get(n, [])), hits.get(n, [])[:15]))

# ---- 页 → 头图 ----
heads_by_page = defaultdict(list)
for f in os.listdir('chars/temp/heads_v4'):
    if f.lower().endswith(('.jpg', '.jpeg', '.png')):
        try:
            pg = int(f.split('_')[0])
        except ValueError:
            continue
        heads_by_page[pg].append(f)

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
known = set()
for p, v in T['person'].items():
    for e in v['entries']:
        known.add(e['file'])
excluded = set(x['file'] if isinstance(x, dict) else x for x in T.get('excluded_by_user', []))

rows = []
for n in TARGETS:
    pick, seen = [], set()
    for pg in hits.get(n, []):
        for f in sorted(heads_by_page.get(pg, [])):
            path = 'chars/temp/heads_v4/' + f
            if path in known or path in excluded or path in seen:
                continue
            seen.add(path)
            pick.append((pg, path))
            if len(pick) >= 12:
                break
        if len(pick) >= 12:
            break
    rows.append((n, pick))
    print('%s：候选 %d 张' % (n, len(pick)))

cols, cell = 6, 140
sheet = Image.new('RGB', (cols * cell, len(rows) * 2 * (cell + 20)), 'white')
dr = ImageDraw.Draw(sheet)
manifest = []
for r, (name, pick) in enumerate(rows):
    dr.text((6, r * 2 * (cell + 20) + 4), 'row%d %s' % (r + 1,
        name.encode('ascii', 'replace').decode()), fill='black')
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
json.dump({'hits': hits, 'candidates': manifest},
          io.open('data/tmp/next_chars_seeds.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

md = ['# 下一批角色候选种子（2026-11-25）', '',
      '方法：OCR 词频表 `data/tmp/ocr_words.json` 的 `where` 映射（名字→出现页）→ 取该页头图',
      '（已排除真值表内五人 + 已排除的 20 张）→ 接触印像 `data/tmp/next_chars_seeds.jpg`',
      '（行序：索灵 / 郑先生 / 周汝琦 / 王先生 / 李大夫 / 老王 / 潘铁右 / 孙亚，格下为页码）。', '']
for name, pick in rows:
    md.append('### %s —— 命中 %d 页，候选 %d 张' % (name, len(hits.get(name, [])), len(pick)))
    md.append('- 命中页：%s' % (hits.get(name, []) or '无'))
    if pick:
        md.append('- 候选：%s' % '、'.join('%s(p%s)' % (os.path.basename(p), pg)
                                        for pg, p in pick))
    md.append('')
io.open('docs/下一批角色候选种子.md', 'w', encoding='utf-8').write('\n'.join(md))
print('\n印像：data/tmp/next_chars_seeds.jpg\n清单：docs/下一批角色候选种子.md')
