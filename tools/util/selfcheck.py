# -*- coding: utf-8 -*-
"""重构后自检：残留引用、目录洁净度、脚本可启动性。"""
import io
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable

DEAD = ['s2_castrefs', 's2_char_crops', 's2_face_seed', 's5c_face_match',
        's5d_consolidate', 's5f_chapter_cast', 's5h_group_merge', 's5i_scan_person',
        's6_page_ref', 's9_name_infer', 's9b_who_cards', 's9c_person_named',
        's9f_named_report', 's5_name_sheet']

print('== 1. 残留引用检查 ==')
bad = []
for base, _d, files in os.walk(ROOT):
    if any(x in base for x in ('.git', 'scratch', '__pycache__', 'dist')):
        continue
    for fn in files:
        if not fn.endswith(('.py', '.md')):
            continue
        p = os.path.join(base, fn)
        try:
            s = io.open(p, encoding='utf-8').read()
        except Exception:
            continue
        for d in DEAD:
            if re.search(r'\b%s\.py\b' % re.escape(d), s):
                bad.append((os.path.relpath(p, ROOT), d))
print('   残留 %d 处 %s' % (len(bad), bad[:6]))

print('== 2. tools 根目录洁净度 ==')
root_py = [f for f in os.listdir(os.path.join(ROOT, 'tools')) if f.endswith('.py')]
print('   根目录 .py：%s' % (root_py or '无'))

print('== 3. 脚本可启动性 ==')
checks = [
    ('tools/util/stats.py', []),
    ('tools/util/overview.py', ['1']),
    ('tools/util/next_targets.py', ['--limit', '3']),
    ('tools/pipeline/step03_page_vlm.py', ['--help']),
    ('tools/pipeline/step06_heads.py', ['--help']),
]
for rel, args in checks:
    r = subprocess.run([PY, os.path.join(ROOT, rel)] + args, cwd=ROOT,
                       capture_output=True, text=True, timeout=300)
    out = (r.stdout or '').strip().splitlines()
    head = out[0][:70] if out else (r.stderr or '').strip().splitlines()[-1][:70]
    print('   %-38s rc=%d  %s' % (rel, r.returncode, head))
