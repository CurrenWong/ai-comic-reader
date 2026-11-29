# -*- coding: utf-8 -*-
"""写唯一真值表（final）。

依据：用户 2026-11-23 上传的图 —— 清凝/老君/玄离 各 10 张（= 679ac59 那版种子）
      ＋ 无限 4 张（用户另一次上传的参考图）
其余一切（旧 K 簇真值表、358/298/167/103 候选集、v2/v3 表）一律作废。

输出：
  data/truth_final.json    唯一真值表（34 条）
  chars/真值表.md          可读版
  data/tmp/truth_final.jpg 配图
并把旧表挪进 data/_superseded/
"""
import io
import json
import os
import shutil
import sys
import time
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
PEOPLE = ['清凝', '老君', '无限', '玄离']

# ⚠️ 防误删护栏（2026-11-25 加）：本脚本只重建"4 人种子版"，
# 而现行真值表是靠用户逐次确认增量长出来的（清凝簇 1294、明王 30 等）。
# 直接跑会把增量全部抹掉 → 已存在时默认拒绝执行。
if '--force' not in sys.argv and os.path.exists('data/truth_final.json'):
    _t = json.load(open('data/truth_final.json', encoding='utf-8'))
    raise SystemExit(
        '拒绝执行：data/truth_final.json 已存在（%d 条）。\n'
        '本脚本只重建 4 人种子版，直接跑会抹掉后续增量（明王 30 等）。\n'
        '要重建请先备份、再显式加 --force。\n当前：%s'
        % (_t.get('total'), _t.get('note', '')[:160]))


seeds = json.load(open('data/tmp/seeds_preswap.json', encoding='utf-8'))
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

REFS = ['data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
        'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg']
REF_SRC = '用户上传 f5a0e02e1d98037d8d64e288.png'

entries = []
for p in ('清凝', '老君', '玄离'):
    for it in seeds[p]:
        entries.append({'file': it['file'], 'person': p,
                        'page': it['page'], 'desc': it['desc'],
                        'source': '确认图(679ac59种子)', 'confirmed_panel': it['confirmed_panel']})
for f in REFS:
    if os.path.exists(f):
        entries.append({'file': f, 'person': '无限', 'page': None,
                        'desc': '用户上传的无限参考图', 'source': REF_SRC,
                        'confirmed_panel': True})

per = {p: [e for e in entries if e['person'] == p] for p in PEOPLE}
pages = {p: sorted({e['page'] for e in per[p] if e['page']}) for p in PEOPLE}

final = {
    'built': time.strftime('%Y-%m-%d %H:%M:%S'),
    'authoritative': True,
    'note': '唯一真值表：清凝/老君/玄离 各 10 张（用户确认图）＋ 无限 4 张（用户上传参考图）。'
            '此前所有真值表（K 簇表、v2、v3 候选集）一律作废。',
    'person': {p: {'files': [e['file'] for e in per[p]],
                   'entries': per[p],
                   'n': len(per[p]),
                   'pages': pages[p],
                   'page_count': len(pages[p])} for p in PEOPLE},
    'total': len(entries),
}
json.dump(final, open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

L = ['# 真值表（唯一版）', '',
     '> 生成 %s' % final['built'],
     '> %s' % final['note'], '',
     '| 人物 | 头图 | 页数 | 页码 |', '|---|---|---|---|']
for p in PEOPLE:
    pg = pages[p]
    L.append('| %s | %d | %d | %s |'
             % (p, len(per[p]), len(pg),
                ' '.join('p%d' % x for x in pg) if pg else '（参考图，无页码）'))
L.append('| **合计** | **%d** | | |' % len(entries))
L += ['', '## 明细', '']
for p in PEOPLE:
    L.append('### %s（%d 张）' % (p, len(per[p])))
    L.append('')
    L.append('| 文件 | 页 | 来源 | 描述 |')
    L.append('|---|---|---|---|')
    for e in per[p]:
        L.append('| `%s` | %s | %s | %s |'
                 % (e['file'], e['page'] or '—', e['source'], e['desc']))
    L.append('')
io.open('chars/真值表.md', 'w', encoding='utf-8').write('\n'.join(L))

# 旧表作废
os.makedirs('data/_superseded', exist_ok=True)
OLD = ['data/truth_v2.json', 'data/truth_v3.json', 'data/truth_seeds.json',
       'chars/真值表v2.md', 'chars/真值表v3.md', 'chars/真值表v2核对.html']
moved = []
for f in OLD:
    if os.path.exists(f):
        dst = os.path.join('data/_superseded', os.path.basename(f))
        shutil.move(f, dst)
        moved.append(dst)
if moved:
    with io.open('data/_superseded/README.md', 'a', encoding='utf-8') as fh:
        fh.write('\n## 真值表作废（%s）\n' % final['built'])
        for m in moved:
            fh.write('- %s —— 已被 data/truth_final.json 取代\n' % m)

# 配图
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

CELL = 132
N = 10
W = 170 + CELL * N
H = (CELL + 42) * len(PEOPLE)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for p in PEOPLE:
    fs = per[p]
    d.text((6, y + 6), p, fill=(20, 20, 20), font=font)
    d.text((6, y + 32), '%d 张（唯一真值表）' % len(fs),
           fill=(110, 110, 110), font=small)
    x = 170
    for e in fs:
        f = e['file']
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            im.thumbnail((CELL - 8, CELL - 26))
            sheet.paste(im, (x + 4, y + 4))
        d.text((x + 4, y + CELL - 24), 'p%s' % (e['page'] or '—'),
               fill=(120, 120, 120), font=small)
        d.text((x + 4, y + CELL - 10), (e['desc'] or '')[:15],
               fill=(100, 100, 100), font=small)
        x += CELL
    d.line([(0, y + CELL + 34), (W, y + CELL + 34)], fill=(232, 232, 232))
    y += CELL + 42
sheet.save('data/tmp/truth_final.jpg', quality=93)

print('唯一真值表：%d 条' % len(entries))
for p in PEOPLE:
    print('  %-4s %2d 张  %s' % (p, len(per[p]),
          ' '.join('p%d' % x for x in pages[p]) if pages[p] else '（上传参考图）'))
print('旧表已作废并挪入 data/_superseded/：%s' % '、'.join(moved))
print('-> data/truth_final.json、chars/真值表.md、data/tmp/truth_final.jpg')
