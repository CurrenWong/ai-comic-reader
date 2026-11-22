# -*- coding: utf-8 -*-
"""离线重算全部人头裁图（不调 API）。

读 data/heads.jsonl + data/panels.jsonl + data/index.json，
按 head_crop.resolve 重新裁，覆盖 chars/heads/*.jpg，并在 heads.jsonl 里补 conv 字段。

用法：
  python tools/util/repair_heads.py --dry     # 只统计会改多少
  python tools/util/repair_heads.py           # 真重算（先备份 heads.jsonl）
"""
import argparse
import io
import json
import os
import shutil
import time

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

import sys
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import head_crop  # noqa: E402

HEADS = 'data/heads.jsonl'


def black_frac(im):
    g = im.convert('L').resize((48, 48))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / float(len(px))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
    panels = {}
    for line in io.open('data/panels.jsonl', encoding='utf-8'):
        r = json.loads(line)
        for pn in r.get('panels', []):
            if 'bbox' in pn:
                panels[(int(r['page']), str(pn.get('id')))] = pn

    recs = [json.loads(l) for l in io.open(HEADS, encoding='utf-8')]
    n_rec = n_img = n_conv = 0
    before, after = [], []
    for rec in recs:
        pn = panels.get((int(rec['page']), str(rec['panel'])))
        e = idx.get(rec['page'])
        if not pn or not e:
            continue
        for hd in rec['heads']:
            fp = os.path.join(ROOT, hd['file'])
            if not os.path.exists(fp):
                continue
            old = Image.open(fp).convert('RGB')
            new, conv = head_crop.crop_head(e['file'], pn['bbox'], hd['bbox_in_panel'])
            if new is None:
                continue
            if conv != hd.get('conv'):
                n_conv += 1
            before.append(black_frac(old))
            after.append(black_frac(new))
            if not a.dry and new.size != old.size:
                pass
            if not a.dry:
                new.save(fp, quality=93)
                hd['conv'] = conv
                hd['size'] = list(new.size)
            n_img += 1
        n_rec += 1

    print('记录 %d，图 %d；其中 %d 张判定为像素坐标' % (n_rec, n_img, n_conv))
    if before:
        print('纯黑占比：改前平均 %.1f%%，改后平均 %.1f%%'
              % (sum(before) / len(before), sum(after) / len(after)))
        bad_b = sum(1 for v in before if v > 30)
        bad_a = sum(1 for v in after if v > 30)
        print('黑边严重(>30%%)的图：改前 %d 张 → 改后 %d 张' % (bad_b, bad_a))

    if a.dry:
        print('（--dry，未写盘）')
        return

    bak = HEADS + '.bak-' + time.strftime('%Y%m%d-%H%M%S')
    shutil.copy2(HEADS, bak)
    with io.open(HEADS, 'w', encoding='utf-8') as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('已重算并写回；备份 %s' % bak)


if __name__ == '__main__':
    main()
