# -*- coding: utf-8 -*-
"""查引用（不限同一行）。"""
import glob
import io

files = (glob.glob('tools/**/*.py', recursive=True)
         + glob.glob('docs/*.md') + glob.glob('*.md') + ['chars/README.md'])
for p in files:
    try:
        s = io.open(p, encoding='utf-8').read()
    except Exception:
        continue
    for ln, line in enumerate(s.split('\n'), 1):
        t = line.strip()
        if any(x in t for x in ('final_', "'merge_map'", 'merge_map.jpg',
                                'person_table', 'cast_sheet')):
            if 'pats' in t or 'grep' in p:
                continue
            print('%s:%d: %s' % (p, ln, t[:130]))
