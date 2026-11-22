# -*- coding: utf-8 -*-
"""终局编号：把 pipeline 排成连续 step01..step20。"""
import glob
import io
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PIPE = os.path.join(ROOT, 'tools', 'pipeline')

# 现名 -> 终名
REN = {
    'step10_rules.py': 'step10_rules.py',
    'step11_anchors.py': 'step11_anchors.py',
    'step12_apply_anchors.py': 'step12_apply_anchors.py',
    'step13_name_by_single.py': 'step13_name_by_single.py',
    'step14_attach_persons.py': 'step14_attach_persons.py',
    'step15_attach_names.py': 'step15_attach_names.py',
    'step16_attach_char_names.py': 'step16_attach_char_names.py',
    'step17_summary.py': 'step17_summary.py',
    'step18_summary_parallel.py': 'step18_summary_parallel.py',
    'step19_gallery.py': 'step19_gallery.py',
    'step20_scan_named.py': 'step20_scan_named.py',
}


def main():
    for old, new in REN.items():
        p = os.path.join(PIPE, old)
        if os.path.exists(p):
            subprocess.run(['git', 'mv', p, os.path.join(PIPE, new)], cwd=ROOT,
                           capture_output=True)

    files = (glob.glob(os.path.join(ROOT, 'tools', '**', '*.py'), recursive=True)
             + [os.path.join(ROOT, f) for f in ('README.md', 'AGENTS.md',
                                                'docs/REPO.md', 'docs/PIPELINE.md')])
    n = 0
    for p in files:
        if not os.path.exists(p):
            continue
        s = io.open(p, encoding='utf-8').read()
        o = s
        for old, new in REN.items():
            s = s.replace(old, new)
            s = re.sub(r'\bimport %s\b' % re.escape(old[:-3]), 'import %s' % new[:-3], s)
            s = re.sub(r'\bfrom %s import\b' % re.escape(old[:-3]),
                       'from %s import' % new[:-3], s)
        if s != o:
            io.open(p, 'w', encoding='utf-8').write(s)
            n += 1
    print('重命名 %d，引用修正 %d' % (len(REN), n))
    print('pipeline:')
    for f in sorted(os.listdir(PIPE)):
        print('   ', f)


if __name__ == '__main__':
    main()
