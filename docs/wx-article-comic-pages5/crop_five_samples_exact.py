# -*- coding: utf-8 -*-
"""用 render_sheets.py 的版式公式算出每页画面区的精确高度，按此裁剪五张样张。"""
import io
import json
import os

from PIL import Image

REPO = os.environ.get('AI_COMIC_READER',
                       os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                    '..', '..')))
ART = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
SRC = os.path.join(REPO, 'data/tmp/interp5c')
DST = os.path.join(ART, 'img')
os.chdir(REPO)

idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
PAGES = [(48, '〇五 约定'), (236, '二七 喜事'), (718, '七三 出关'),
         (875, '八六 聚集'), (957, '九二 天真')]

report = []
for pg, title in PAGES:
    page_file = idx[pg]['file']
    p = os.path.join(REPO, page_file.replace('/', os.sep))
    if not os.path.exists(p):
        print('p%d 原页图不存在：%s' % (pg, page_file))
        continue
    W, Hp = Image.open(p).size
    sc = min(2.0, 1100 / W)
    W2, H2 = int(W * sc), int(Hp * sc)

    src = os.path.join(SRC, 'p%04d_解读框版v2.jpg' % pg)
    im = Image.open(src).convert('RGB')
    SW, SH = im.size
    print('p%04d %-8s 原页 %-12s sc=%.3f → 画面区应为 %-12s；框版实为 %s'
          % (pg, title, (W, Hp), sc, (W2, H2), (SW, SH)))
    if SW != W2:
        print('    ⚠ 宽度不符（%d vs %d），按比例换算' % (SW, W2))
        H2 = int(H2 * SW / W2)

    cut = min(H2, SH)
    crop = im.crop((0, 0, SW, cut))
    crop = crop.resize((1080, int(crop.size[1] * 1080 / crop.size[0])), Image.LANCZOS)
    dst = os.path.join(DST, 'sample_p%04d.jpg' % pg)
    crop.save(dst, quality=90, optimize=True)
    report.append((pg, title, H2, cut, crop.size, os.path.getsize(dst) / 1024))
    print('    → 裁线 y=%d（画面区底）输出 %s  %.0f KB'
          % (cut, crop.size, os.path.getsize(dst) / 1024))

print('\n=== 五张样张 ===')
for pg, title, H2, cut, size, kb in report:
    print('   sample_p%04d.jpg  %-9s %s  %.0f KB' % (pg, title, size, kb))
io.open(os.path.join(ART, 'sample_crop_report.txt'), 'w', encoding='utf-8').write(
    '\n'.join('p%d panel_h=%d cut=%d out=%s' % (r[0], r[2], r[3], r[4]) for r in report))
