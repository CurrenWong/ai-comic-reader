# -*- coding: utf-8 -*-
"""只读预览：① 未被格覆盖区域跑检测，能补回多少头 ② 大特写闸门各档取舍
   不写任何库文件（候选只存 data/tmp/fillgap_preview/），零 API。"""
import io
import json
import os
import statistics
import sys

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import step06_heads as S  # noqa: E402

OUT = 'data/tmp/fillgap_preview'
os.makedirs(OUT, exist_ok=True)
N = 30
PAGES = list(range(30, 1028, 33))[:N]
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
rows = {json.loads(l)['page']: json.loads(l)
        for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()}
print('抽样 %d 页：%s' % (len(PAGES), PAGES))

COLS, ROWS = 20, 28
cands = []
stat = []
for pg in PAGES:
    r = rows.get(pg)
    ent = idx.get(pg)
    if not r or not ent:
        continue
    panels = [p['bbox'] for p in (r.get('panels') or []) if p.get('bbox')]
    if not panels:
        continue
    # 哪些行完全没有格（按 28 行的粗网格）
    rowcov = []
    for i in range(ROWS):
        y = (i + 0.5) / ROWS * 1000
        cov = sum(1 for j in range(COLS)
                  if any(p[0] <= (j + 0.5) / COLS * 1000 <= p[0] + p[2]
                         and p[1] <= y <= p[1] + p[3] for p in panels))
        rowcov.append(cov / COLS)
    uncov = [i for i, c in enumerate(rowcov) if c < 0.2]
    # 连续未覆盖行 → 条带
    bands = []
    for i in uncov:
        if bands and i == bands[-1][1] + 1:
            bands[-1][1] = i
        else:
            bands.append([i, i])
    im = Image.open(ent['file']).convert('RGB')
    W, H = im.size
    got = 0
    for y0, y1 in bands:
        if (y1 - y0 + 1) / ROWS < 0.04:            # 忽略太薄的条（页眉线等）
            continue
        a, b = y0 / ROWS * 1000, (y1 + 1) / ROWS * 1000
        crop = im.crop((0, int(a / 1000 * H), W, int(b / 1000 * H)))
        big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
        bw, bh = big.size
        boxes, scores = S.detect_tiled(big, 0.25)
        for (x, y, w, h), sc in zip(boxes, scores):
            ar = max(w, h) / max(1.0, min(w, h))
            area = (w * h) / float(bw * bh)
            if w < 14 or h < 14 or ar > 2.2:
                continue
            # 三档面积闸门
            v0 = area <= 0.5                       # 现行
            v1 = not (area > 0.5 and ar > 1.8)     # 组合判据
            v2 = area <= 0.75                      # 放宽
            gx = x / bw * W
            gy = a / 1000 * H + y / bh * (b - a) / 1000 * H
            gw = w / bw * W
            gh = h / bh * (b - a) / 1000 * H
            cands.append({'page': pg, 'score': round(sc, 3), 'area': round(area, 3),
                          'ar': round(ar, 2), 'v0': v0, 'v1': v1, 'v2': v2,
                          'box': [int(gx), int(gy), int(gw), int(gh)], 'file': ent['file'],
                          'true_panel': False})
            got += 1
    stat.append({'page': pg, 'uncov_rows': len(uncov), 'bands': len(bands), 'cands': got})

tot = len(cands)
print('\n=== ① 未被格覆盖区能补回多少头（抽样 %d 页）===' % len(stat))
print('   抽样页中位数：未覆盖行 %d/28（%.0f%% 页高）｜ 条带 %d 个'
      % (statistics.median([s['uncov_rows'] for s in stat]),
         100 * statistics.median([s['uncov_rows'] for s in stat]) / 28,
         statistics.median([s['bands'] for s in stat])))
print('   检出候选合计 %d 个 ｜ 每页均值 %.1f 个 ｜ 外推全书（1017 页）：约 %d 个头'
      % (tot, tot / len(stat), int(tot / len(stat) * 1017)))
print('\n=== ② 面积闸门三档（同一批候选）===')
for k, name in [('v0', '现行：面积≤0.5'), ('v1', '组合：面积>0.5 且 宽高比>1.8 才丢'),
                ('v2', '放宽：面积≤0.75')]:
    n = sum(1 for c in cands if c[k])
    print('   %-28s 通过 %4d / %d（多出 %+d）' % (name, n, tot, n - sum(
        1 for c in cands if c['v0'])))
big = [c for c in cands if c['area'] > 0.5]
print('   争议集（面积>0.5）：%d 个（%s）' % (len(big),
      '它们的宽高比中位 %.2f，即多为"方/竖的大脸"' %
      statistics.median([c['ar'] for c in big]) if big else '无'))

# ---------- 接触印像（随机取 48 个候选）----------
import random
random.seed(7)
pick = random.sample(cands, min(48, len(cands)))
cols, cell, pad = 8, 190, 6


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


rowsn = (len(pick) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (cell + pad) + 16, rowsn * (cell + 34) + 60), 'white')
d = ImageDraw.Draw(sheet)
d.text((12, 10), '未被格覆盖区域的检出候选（抽样 %d 页，随机 48 个）—— 请目验：是不是真头？'
       % len(stat), font=font(24, True), fill='black')
d.text((12, 38), '红框=面积>0.5（现行规则会丢）· 绿框=现行通过 ｜ 标注 sc/面积/宽高比/页'
       % (), font=font(16), fill=(150, 40, 40))
man = []
for i, c in enumerate(pick):
    r0, cc = divmod(i, cols)
    ox, oy = 12 + cc * (cell + pad), 60 + r0 * (cell + 34)
    try:
        im = Image.open(c['file']).convert('RGB')
        x, y, w, h = c['box']
        cr = im.crop((x, y, x + w, y + h))
        s2 = cell / max(cr.size)
        sheet.paste(cr.resize((max(1, int(cr.size[0] * s2)), max(1, int(cr.size[1] * s2)))),
                    (ox, oy))
    except Exception:
        continue
    col = (200, 40, 40) if c['area'] > 0.5 else (25, 130, 70)
    d.rectangle([ox - 2, oy - 2, ox + cell, oy + cell], outline=col, width=3)
    d.text((ox, oy + cell + 2), 'sc%.2f 面积%.2f 比%.2f p%d'
           % (c['score'], c['area'], c['ar'], c['page']), font=font(13, True), fill=col)
    man.append(c)
p = os.path.join(OUT, '未覆盖区候选_48个.jpg')
sheet.save(p, quality=86)
json.dump({'pages': PAGES, 'stat': stat, 'cands': cands},
          io.open(os.path.join(OUT, 'preview.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n印像 -> %s %s ｜ 明细 -> %s/preview.json' % (p, sheet.size, OUT))
