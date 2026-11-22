# -*- coding: utf-8 -*-
"""补跑缺失页的「页面结构化」（step03），并发 + 断点续跑。

用法：
  python tools/util/fill_pages.py --workers 8
中断后重跑同命令即可（已完成的页会跳过）。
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
import step03_page_vlm as s3  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'pages.vlm.jsonl')
LOCK = threading.Lock()


def done_set():
    s = set()
    if os.path.exists(OUT):
        for line in io.open(OUT, encoding='utf-8'):
            try:
                s.add(json.loads(line)['file'])
            except Exception:
                pass
    return s


def work(e):
    p = os.path.join(ROOT, e['file'])
    t0 = time.time()
    try:
        data, u = s3.run(p, 1.6)
    except Exception as ex:
        return {'file': e['file'], 'error': str(ex)[:200]}
    return {'file': e['file'], 'vlm': data, 'usage': u,
            'wall': round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    idx = json.load(open('data/index.json', encoding='utf-8'))['entries']
    have = done_set()
    todo = [e for e in idx if e['file'] not in have]
    if a.limit:
        todo = todo[:a.limit]
    print('待补 %d 页，并发 %d' % (len(todo), a.workers), flush=True)
    if not todo:
        return

    n = ok = err = 0
    t0 = time.time()
    with io.open(OUT, 'a', encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:
        for rec in ex.map(work, todo):
            n += 1
            if 'error' in rec:
                err += 1
            else:
                ok += 1
            with LOCK:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
            if n % 20 == 0:
                el = (time.time() - t0) / 60
                print('  %d/%d  成功 %d 失败 %d  已用 %.0f 分钟'
                      % (n, len(todo), ok, err, el), flush=True)
    print('完成 %d 页：成功 %d，失败 %d，用时 %.1f 分钟'
          % (n, ok, err, (time.time() - t0) / 60))


if __name__ == '__main__':
    main()
