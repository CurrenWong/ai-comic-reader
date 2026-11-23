# -*- coding: utf-8 -*-
"""按用户规则分流本轮候选：蓝发无绑带→无限；蓝发有头带→老君。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

# 本轮候选：页号 → 描述关键词（用于定位具体头文件）
CAND = [
    (117, '蓝色中长发'), (701, '蓝黑色中长发'), (829, '黑色中长发'), (462, '黑色长发束起'),
    (709, '蓝灰色短发'), (709, '蓝黑色长发'), (317, '深蓝黑长发束起'), (103, '黑色中长发侧分'),
    (727, '深蓝长发'), (822, '蓝色中长发'), (803, '棕色短发'), (307, '黑色中长发'),
    (108, '深蓝长发'), (520, '蓝色长发'), (103, '深蓝色中长发'), (566, '深蓝长发'),
    (516, '蓝色中长发'), (392, '深蓝色中长发'), (214, '深蓝长发'), (113, '黑色束发髻'),
]

BAND = ('头带', '额带', '白带', '黑带', '额前有黑带', '额带白纹头带', '白纹头带')

heads = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        heads.setdefault((int(r['page']), h.get('desc') or ''), h['file'])

wx_add, lj_add, unk = [], [], []
for pg, kw in CAND:
    hit = None
    for (p, d), f in heads.items():
        if p == pg and d.startswith(kw):
            hit = (f, d)
            break
    if not hit:
        unk.append((pg, kw, '未找到'))
        continue
    f, d = hit
    has_band = any(b in d for b in BAND)
    is_blue = any(c in d for c in ('蓝', '青'))
    if is_blue and not has_band:
        wx_add.append((f, pg, d))
    elif is_blue and has_band:
        lj_add.append((f, pg, d))
    else:
        unk.append((f, pg, d))

print('→ 无限（蓝发无绑带）%d 张：' % len(wx_add))
for f, pg, d in wx_add:
    print('   p%-4d %s' % (pg, d[:40]))
print('\n→ 老君（蓝发有头带）%d 张：' % len(lj_add))
for f, pg, d in lj_add:
    print('   p%-4d %s' % (pg, d[:40]))
print('\n→ 另作他类 %d：' % len(unk))
for f, pg, d in unk:
    print('   %s p%-4s %s' % (os.path.basename(f) if os.path.exists(str(f)) else '?', pg,
                              str(d)[:40]))

names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

wx = names.setdefault('无限', {'clusters': [], 'files': [], 'exclude': []})
cur = pf.setdefault('无限', [])
n0 = len(cur)
for f, _pg, _d in wx_add:
    if f not in cur:
        cur.append(f)
        wx['files'].append(f)
lj = pf.setdefault('老君', [])
m0 = len(lj)
for f, _pg, _d in lj_add:
    if f not in lj:
        lj.append(f)

json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(pf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n无限 %d → %d 张；老君 %d → %d 张' % (n0, len(pf['无限']), m0, len(pf['老君'])))
