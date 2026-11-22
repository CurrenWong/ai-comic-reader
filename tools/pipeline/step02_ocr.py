# -*- coding: utf-8 -*-
"""S3 逐页 OCR。产物 data/ocr.jsonl（一行一页）。

- 2× LANCZOS 放大后识别（实测必要）
- 坐标折回原图尺度并归一化到 0-1000，便于与 VLM 的 bbox 对齐
- 幂等：同一页 sha1 已存在则跳过（--force 重跑）
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

IDX = os.path.join(ROOT, 'data', 'index.json')
OUT = os.path.join(ROOT, 'data', 'ocr.jsonl')

_ocr = None


def engine():
    global _ocr
    if _ocr is None:
        _ocr = RapidOCR()
    return _ocr


def ocr_page(path, up=2):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    big = np.array(im.resize((w * up, h * up), Image.LANCZOS))
    res, _ = engine()(big)
    lines = []
    for box, txt, conf in (res or []):
        xs = [p[0] / up for p in box]
        ys = [p[1] / up for p in box]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        lines.append({
            'text': txt,
            'conf': round(float(conf), 3),
            'box': [round(v, 1) for v in (x0, y0, x1, y1)],
            'norm': [round(x0 / w * 1000), round(y0 / h * 1000),
                     round((x1 - x0) / w * 1000), round((y1 - y0) / h * 1000)],
        })
    lines.sort(key=lambda l: (l['box'][1], l['box'][0]))
    return lines, [w, h]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', help='章节名子串，如 〇一清凝')
    ap.add_argument('--pages', help='逗号分隔的全局页号')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()

    idx = json.load(open(IDX, encoding='utf-8'))
    entries = idx['entries']
    if a.chapter:
        entries = [e for e in entries if a.chapter in e['chapter']]
    if a.pages:
        want = {int(x) for x in a.pages.split(',')}
        entries = [e for e in entries if e['page'] in want]
    if a.limit:
        entries = entries[:a.limit]

    done = set()
    if os.path.exists(OUT) and not a.force:
        for line in open(OUT, encoding='utf-8'):
            try:
                done.add(json.loads(line)['sha1'])
            except Exception:
                pass
    print('待处理 %d 页，已完成 %d' % (len(entries), len(done)))

    t_all = time.time()
    n = 0
    with open(OUT, 'a', encoding='utf-8') as f:
        for e in entries:
            if e['sha1'] in done:
                continue
            p = os.path.join(ROOT, e['file'])
            t0 = time.time()
            lines, size = ocr_page(p)
            rec = {'page': e['page'], 'file': e['file'], 'sha1': e['sha1'],
                   'size': size, 'lines': lines, 'n': len(lines),
                   'sec': round(time.time() - t0, 2)}
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            f.flush()
            n += 1
            print('  p%04d %-34s lines=%2d %.1fs' % (e['page'], e['chapter'][:16], len(lines), rec['sec']))
    dt = time.time() - t_all
    print('完成 %d 页，%.1f 分钟，均值 %.2f s/页' % (n, dt / 60, dt / max(n, 1)))


if __name__ == '__main__':
    sys.exit(main())
