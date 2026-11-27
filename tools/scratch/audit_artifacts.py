# -*- coding: utf-8 -*-
"""盘点 data/tmp/interp5c 的产物：按时间排序列出，标出哪些是口径A（25391e0）之前的陈旧图。"""
import io
import json
import os
import time
import zipfile

os.chdir(r'D:\Project\AI_comic_reader')
D = 'data/tmp/interp5c'
A_TIME = os.path.getmtime('tools/scratch/apply_policy_A.py')  # 口径A脚本落盘时刻≈A生效
print('口径 A 生效参照时刻：%s\n' % time.strftime('%m-%d %H:%M', time.localtime(A_TIME)))
rows = []
for f in sorted(os.listdir(D)):
    p = os.path.join(D, f)
    if not os.path.isfile(p):
        continue
    mt = os.path.getmtime(p)
    rows.append((mt, f, os.path.getsize(p) // 1024, '陈旧(口径A前)' if mt < A_TIME else '当前'))
for mt, f, kb, tag in sorted(rows):
    print('  %s  %-44s %6d KB  %s' % (time.strftime('%m-%d %H:%M', time.localtime(mt)), f, kb, tag))
print('\n各 zip 里装的框版是哪个口径（按帧内文件时间判断）：')
for z in [f for f in os.listdir(D) if f.endswith('.zip')]:
    try:
        zf = zipfile.ZipFile(os.path.join(D, z))
        vs = sorted({i.date_time[:5] for i in zf.infolist() if '_解读框版' in i.filename})
        tag = '陈旧' if (vs and time.mktime(vs[-1] + (0, 0, -1)) < A_TIME) else '当前'
        print('  %-28s 内框版日期 %s → %s' % (z, vs, tag))
    except Exception as e:
        print('  %-28s 读取失败 %s' % (z, e))
