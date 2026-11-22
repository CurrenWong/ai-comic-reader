# -*- coding: utf-8 -*-
"""把 chars/ 根目录的拼图移进 chars/img/，并修正所有写死路径。"""
import io
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

os.makedirs('chars/img', exist_ok=True)
moved = []
for f in sorted(os.listdir('chars')):
    if f.lower().endswith(('.jpg', '.png')) and os.path.isfile(os.path.join('chars', f)):
        dst = os.path.join('chars', 'img', f)
        if os.path.exists(dst):
            os.remove(dst)
        shutil.move(os.path.join('chars', f), dst)
        moved.append(f)
print('移入 chars/img：%d 个' % len(moved))

PATCH = [
    ('tools/util/merge_final.py',
     "out = os.path.join(ROOT, 'chars', 'final_%s.jpg' % name)",
     "out = os.path.join(ROOT, 'chars', 'img', 'final_%s.jpg' % name)"),
    ('tools/util/merge_map.py',
     "sheet.save(os.path.join(ROOT, 'chars', 'merge_map.jpg'), quality=92)",
     "sheet.save(os.path.join(ROOT, 'chars', 'img', 'merge_map.jpg'), quality=92)"),
    ('tools/util/merge_map.py',
     "print('-> chars/merge_map.jpg', sheet.size)",
     "print('-> chars/img/merge_map.jpg', sheet.size)"),
    ('tools/util/person_table.py',
     "OUT = os.path.join(ROOT, 'chars', 'person_table.jpg')",
     "OUT = os.path.join(ROOT, 'chars', 'img', 'person_table.jpg')"),
    ('tools/scratch/cast_sheet.py',
     "OUT = os.path.join(ROOT, 'chars', 'cast_sheet.jpg')",
     "OUT = os.path.join(ROOT, 'chars', 'img', 'cast_sheet.jpg')"),
]
for p, a, b in PATCH:
    if not os.path.exists(p):
        continue
    s = io.open(p, encoding='utf-8').read()
    if a in s:
        io.open(p, 'w', encoding='utf-8').write(s.replace(a, b))
        print('修正', p)

# 生成目录要存在，免得脚本报错
for p in ('tools/util/merge_final.py', 'tools/util/merge_map.py',
          'tools/util/person_table.py'):
    s = io.open(p, encoding='utf-8').read()
    if "os.makedirs(os.path.join(ROOT, 'chars', 'img'), exist_ok=True)" not in s:
        lines = s.split('\n')
        for i, l in enumerate(lines):
            if l.startswith('def main'):
                lines.insert(i + 1, "    os.makedirs(os.path.join(ROOT, 'chars', 'img'), exist_ok=True)")
                break
        io.open(p, 'w', encoding='utf-8').write('\n'.join(lines))
        print('加建目录', p)
