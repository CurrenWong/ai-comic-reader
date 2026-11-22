# -*- coding: utf-8 -*-
"""并发重生成若干章摘要（比 m1_run 串行快很多）。

用法：python tools/pipeline/step18_summary_parallel.py --chapters 清凝,医者,无限 --workers 3
"""
import argparse
import concurrent.futures as cf
import io
import os
import re
import subprocess
import sys
import time


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

PY = sys.executable


def run(args):
    t0 = time.time()
    r = subprocess.run([PY, os.path.join(ROOT, 'tools', 'step17_summary.py'), '--chapter', args],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    return args, r.returncode, (r.stdout or '').strip().splitlines()[-1:], round(time.time() - t0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapters', required=True, help='章节名子串，逗号分隔')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    items = [x.strip() for x in a.chapters.split(',') if x.strip()]
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for name, rc, out, dt in ex.map(run, items):
            print('%-8s rc=%d %5.1fs  %s' % (name, rc, dt, ' / '.join(out)), flush=True)
    print('合计 %.1f 秒（并发 %d）' % (time.time() - t0, a.workers))


if __name__ == '__main__':
    main()
