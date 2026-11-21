# -*- coding: utf-8 -*-
"""S2 参考图集 v2：用 OCR 找到名字标签，再按标签位置向上裁角色立绘。

关系图里每个角色都是「立绘在上、名字标签在下/旁」，标签是白底黑字，OCR 很稳。
比让 VLM 直接给框可靠得多（实测 VLM 会给出互相重叠的大框）。
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from rapidocr_onnxruntime import RapidOCR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAST = os.path.join(ROOT, 'src', 'cast_luoxiaohei.png')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')
REFS = os.path.join(ROOT, 'chars', 'refs')
SHEET = os.path.join(ROOT, 'chars', 'contact_sheet.jpg')

UP = 2
WIN_W = 340          # 裁切宽度（原图尺度）
WIN_H = 470          # 裁切高度
GAP = 6              # 与标签的间距


def ocr_labels(im):
    w, h = im.size
    big = np.array(im.resize((w * UP, h * UP), Image.LANCZOS))
    res, _ = RapidOCR()(big)
    out = []
    for box, txt, conf in (res or []):
        xs = [p[0] / UP for p in box]
        ys = [p[1] / UP for p in box]
        out.append((txt.strip(), min(xs), min(ys), max(xs), max(ys), conf))
    return out


def main():
    os.makedirs(REFS, exist_ok=True)
    im = Image.open(CAST).convert('RGB')
    W, H = im.size
    labels = ocr_labels(im)
    print('OCR 文本块', len(labels))

    roster = json.load(open(ROSTER, encoding='utf-8'))['chars']
    by_name = {}
    for c in roster:
        by_name[c['name']] = c
        for a in c.get('alias') or []:
            by_name.setdefault(a, c)

    kept, missed = [], []
    used = set()
    for c in roster:
        nm = c['name']
        hit = None
        for txt, x0, y0, x1, y1, conf in labels:
            t = txt.replace(' ', '')
            if t == nm or (len(nm) >= 2 and t.startswith(nm)):
                hit = (txt, x0, y0, x1, y1, conf)
                break
        if not hit:
            missed.append(nm)
            continue
        txt, x0, y0, x1, y1, conf = hit
        cx = (x0 + x1) / 2
        top = max(0, y0 - GAP - WIN_H)
        box = (int(max(0, cx - WIN_W / 2)), int(top),
               int(min(W, cx + WIN_W / 2)), int(min(H, y0 - GAP)))
        if box[2] - box[0] < 60 or box[3] - box[1] < 80:
            missed.append(nm + '（框太小）')
            continue
        crop = im.crop(box)
        crop.save(os.path.join(REFS, '%s.jpg' % c['id']), quality=93)
        kept.append({'id': c['id'], 'name': nm, 'label': txt, 'conf': round(conf, 2),
                     'label_box': [round(v) for v in (x0, y0, x1, y1)],
                     'crop_box': list(box), 'size': crop.size})
        used.add(nm)

    json.dump(kept, open(os.path.join(ROOT, 'data', 'chars', 'refs_index.json'), 'w',
                         encoding='utf-8'), ensure_ascii=False, indent=1)

    cols, cell = 5, 230
    rows = (len(kept) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell, rows * (cell + 40)), (250, 250, 248))
    d = ImageDraw.Draw(sheet)
    for i, k in enumerate(kept):
        c = Image.open(os.path.join(REFS, '%s.jpg' % k['id'])).convert('RGB')
        c.thumbnail((cell - 14, cell - 14))
        x = (i % cols) * cell
        y = (i // cols) * (cell + 40)
        sheet.paste(c, (x + (cell - c.size[0]) // 2, y + (cell - 14 - c.size[1]) // 2))
        d.text((x + 6, y + cell + 8), k['name'], fill=(15, 15, 15))
        d.rectangle([x, y, x + cell - 1, y + cell + 39], outline=(220, 220, 215))
    sheet.save(SHEET, quality=92)

    print('命中 %d / %d' % (len(kept), len(roster)))
    if missed:
        print('未命中:', '、'.join(missed))
    print('->', SHEET, sheet.size)


if __name__ == '__main__':
    sys.exit(main())
