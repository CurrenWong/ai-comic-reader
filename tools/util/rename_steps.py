# -*- coding: utf-8 -*-
"""把 pipeline 模块统一改成 stepNN_ 前缀（数字开头无法 import）。"""
import sys
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
PIPE = os.path.join(ROOT, 'tools', 'pipeline')


def main():
    ren = {}
    for fn in sorted(os.listdir(PIPE)):
        if fn.endswith('.py'):
            m = re.match(r'^(\d\d)_(.+)\.py$', fn)
            if m:
                ren[fn] = 'step%s_%s.py' % (m.group(1), m.group(2))
    for old, new in ren.items():
        subprocess.run(['git', 'mv', os.path.join(PIPE, old), os.path.join(PIPE, new)],
                       cwd=ROOT, capture_output=True)
    print('重命名 %d 个' % len(ren))

    # 修引用：import step02_ocr -> import step02_ocr；'step04_bubbles.py' -> 'stepstep04_bubbles.py'
    for base, _d, files in os.walk(os.path.join(ROOT, 'tools')):
        if 'scratch' in base:
            continue
        for fn in files:
            if not fn.endswith('.py'):
                continue
            p = os.path.join(base, fn)
            s = open(p, encoding='utf-8').read()
            o = s
            for old, new in ren.items():
                stem_old = old[:-3]
                stem_new = new[:-3]
                s = s.replace(old, new)
                s = re.sub(r'\bimport %s\b' % re.escape(stem_old),
                           'import %s' % stem_new, s)
                s = re.sub(r'\bfrom %s import\b' % re.escape(stem_old),
                           'from %s import' % stem_new, s)
            if s != o:
                open(p, 'w', encoding='utf-8').write(s)
    print('引用已更新')


if __name__ == '__main__':
    main()
