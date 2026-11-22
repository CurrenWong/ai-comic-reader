# -*- coding: utf-8 -*-
"""补跑缺失页的 OCR（本地 CPU，并发 + 断点续跑）。

用法：
  python tools/util/fill_ocr.py --workers 4 --limit 200
"""
import argparse
import concurrent.futures as cf
import io
import json
import os
import sys
import threading
import time

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import step02_ocr as s2  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'ocr.jsonl')
LOCK = threading.Lock()
_local = threading.local()


def my_engine():
    if not hasattr(_local, 'eng'):
        from rapidocr_onnxruntime import RapidOCR
        _local.eng = RapidOCR()
    return _local.eng


def ocr_page_thread(path):
    from PIL import Image
    import numpy as np
    im = Image.open(path).convert('RGB')
    w, h = im.size
    big = np.array(im.resize((w * 2, h * 2), Image.LANCZOS))
    res, _ = my_engine()(big)
    lines = []
    for box, txt, conf in (res or []):
        xs = [p[0] / 2 for p in box]
        ys = [p[1] / 2 for p in box]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        lines.append({'text': txt, 'conf': round(float(conf), 3),
                      'box': [round(v, 1) for v in (x0, y0, x1, y1)],
                      'norm': [round(x0 / w * 1000), round(y0 / h * 1000),
                               round((x1 - x0) / w * 1000), round((y1 - y0) / h * 1000)]})
    lines.sort(key=lambda l: (l['box'][1], l['box'][0]))
    return lines, [w, h]


def work(e):
    p = os.path.join(ROOT, e['file'])
    try:
        lines, size = ocr_page_thread(p)
        return {'page': e['page'], 'file': e['file'], 'lines': lines, 'size': size}
    except Exception as ex:
        return {'page': e['page'], 'file': e['file'], 'error': str(ex)[:200]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    idx = json.load(open('data/index.json', encoding='utf-8'))['entries']
    have = set()
    if os.path.exists(OUT):
        for line in io.open(OUT, encoding='utf-8'):
            try:
                have.add(int(json.loads(line)['page']))
            except Exception:
                pass
    todo = [e for e in idx if e['page'] not in have]
    if a.limit:
        todo = todo[:a.limit]
    print('待补 OCR %d 页，并发 %d' % (len(todo), a.workers), flush=True)
    if not todo:
        return

    n = ok = 0
    t0 = time.time()
    with io.open(OUT, 'a', encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:
        for rec in ex.map(work, todo):
            n += 1
            if 'error' not in rec:
                ok += 1
            with LOCK:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
            if n % 25 == 0:
                print('  %d/%d 成功 %d 已用 %.1f 分钟'
                      % (n, len(todo), ok, (time.time() - t0) / 60), flush=True)
    print('完成 %d 页：成功 %d，用时 %.1f 分钟'
          % (n, ok, (time.time() - t0) / 60))


if __name__ == '__main__':
    main()
