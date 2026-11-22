# -*- coding: utf-8 -*-
"""把 to_name.csv 里填好的名字导入（走 name_person 的同一套逻辑）。

  python tools/util/import_names.py            # 只报告
  python tools/util/import_names.py --apply    # 真写
"""
import argparse
import csv
import os
import subprocess
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

CSV_PATH = os.path.join(ROOT, 'data', 'chars', 'to_name.csv')
PY = sys.executable

ap = argparse.ArgumentParser()
ap.add_argument('--apply', action='store_true')
ap.add_argument('--csv', default=CSV_PATH)
a = ap.parse_args()

rows = list(csv.DictReader(open(a.csv, encoding='utf-8-sig')))
todo = [(r['pid'], (r.get('name') or '').strip()) for r in rows if (r.get('name') or '').strip()]
print('待导入 %d 条（CSV 共 %d 行）' % (len(todo), len(rows)))
for pid, name in todo:
    print('  %-12s → %s' % (pid, name))

if not a.apply:
    print('（未写入；加 --apply 执行）')
    raise SystemExit(0)

ok = 0
for pid, name in todo:
    r = subprocess.run([PY, os.path.join(ROOT, 'tools', 'name_person.py'),
                        '--pid', pid, '--name', name],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    if r.returncode == 0:
        ok += 1
        print('  ✓', (r.stdout or '').strip().splitlines()[-1])
    else:
        print('  ✗', pid, (r.stderr or '')[-120:])
print('完成 %d / %d' % (ok, len(todo)))
