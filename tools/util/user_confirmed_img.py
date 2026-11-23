# -*- coding: utf-8 -*-
"""按「用户确认版」出图：主体 = 你确认的那一格面板；下方缩略条 = 该格里的头部裁图。

这样不会把同格的其他人误当成角色本人。
"""
import io
import json
import os
import sys
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

un = json.load(open('data/user_names.json', encoding='utf-8'))
graph = json.load(open('data/person_graph3.json', encoding='utf-8'))
persons = {p['id']: p for p in graph['persons']}

by_page = defaultdict(lambda: defaultdict(list))
for fn in os.listdir('chars/temp/heads_v4'):
    if fn.endswith('.jpg'):
        parts = fn[:-4].split('_')
        if len(parts) >= 3:
            by_page[parts[0]][parts[1]].append('chars/temp/heads_v4/' + fn)

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

norm = lambda f: os.path.basename(f).lstrip('p')


def heads_for(panel_file):
    b = norm(panel_file).split('_')
    if len(b) < 2:
        return []
    d = by_page.get(b[0], {})
    return sorted(d.get(b[1], []) or [f for ps in d.values() for f in ps])


PER = 14
CW, CH = 132, 190
ORDER = ['清凝', '老君', '无限', '玄离', '郑先生']
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

rows = []
for p in ORDER:
    v = un.get(p)
    if not v:
        continue
    items = []
    for q in v.get('pids') or []:
        info = persons.get(q, {})
        items += [(f, q) for f in info.get('members', [])]
    items += [(f, '补入') for f in v.get('extra_members') or []]
    seen, uniq = set(), []
    for f, q in items:
        b = norm(f)
        if b in seen:
            continue
        seen.add(b)
        uniq.append((f, q))
    rows.append((p, v, uniq))

W = 210 + CW * PER
H = (CH + 48) * len(rows)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)

y = 0
for p, v, uniq in rows:
    step = max(1, len(uniq) // PER)
    picked = uniq[::step][:PER]
    d.text((6, y + 6), p, fill=(20, 20, 20), font=font)
    d.text((6, y + 34), '确认 %d 格' % len(uniq), fill=(110, 110, 110), font=small)
    d.text((6, y + 54), '簇：' + ('、'.join(v.get('pids') or []) or '—'),
           fill=(110, 110, 110), font=small)
    x = 210
    for f, q in picked:
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            im.thumbnail((CW - 6, 110))
            sheet.paste(im, (x + 3, y + 4))
        b = norm(f).split('_')
        page = int(b[0]) if b[0].isdigit() else '?'
        d.text((x + 3, y + 116), 'p%d %s' % (page, q), fill=(120, 120, 120), font=small)
        # 该格里的头部裁图缩略条
        hx = x + 3
        for h in heads_for(f)[:4]:
            if os.path.exists(h):
                hi = Image.open(h).convert('RGB')
                hi.thumbnail((30, 30))
                sheet.paste(hi, (hx, y + 132))
            hx += 32
        x += CW
    d.line([(0, y + CH + 40), (W, y + CH + 40)], fill=(232, 232, 232))
    y += CH + 48

sheet.save('data/tmp/user_confirmed.jpg', quality=93)
print('-> data/tmp/user_confirmed.jpg', sheet.size)
for p, v, uniq in rows:
    print('  %-4s 确认 %d 格' % (p, len(uniq)))
