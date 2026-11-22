# -*- coding: utf-8 -*-
import io
import sys

for f in ['tools/util/stats.py', 'tools/pipeline/step03_page_vlm.py',
          'tools/pipeline/step17_summary.py', 'tools/pipeline/run_all.py']:
    print('=== ' + f)
    print(''.join(io.open(f, encoding='utf-8').readlines()[:14]))
