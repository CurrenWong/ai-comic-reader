# -*- coding: utf-8 -*-
"""整理 chars/：一次性/实验性拼图移入 chars/temp/，保留当前有效产物。"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.join(ROOT, 'chars', 'img'))

KEEP = {
    'final_清凝.jpg', 'final_老君.jpg', 'final_无限.jpg', 'final_玄离.jpg',
    'final_郑先生.jpg', 'merge_map.jpg', 'person_table.jpg', 'cast_sheet.jpg',
}
TEMP = os.path.join('temp', 'sheets')
os.makedirs(TEMP, exist_ok=True)

moved = []
for f in sorted(os.listdir('.')):
    if not f.lower().endswith(('.jpg', '.jpeg', '.png')):
        continue
    if f in KEEP:
        continue
    dst = os.path.join(TEMP, f)
    if os.path.exists(dst):
        os.remove(dst)
    shutil.move(f, dst)
    moved.append(f)

print('移入 chars/temp/sheets：%d 个' % len(moved))
for f in moved:
    print('   ', f)
print('chars/ 根目录保留：')
for f in sorted(os.listdir('.')):
    if f.lower().endswith(('.jpg', '.png')):
        print('   ', f)
