# -*- coding: utf-8 -*-
"""重跑分族统计、重出清单、重渲真值表。"""
import io
import os
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')

# 清单脚本里已确认的簇要跟着更新
P = 'tools/scratch/write_sheet_index.py'
s = io.open(P, encoding='utf-8').read()
old = "CONFIRMED = {1294}      # 已由用户确认为清凝，从「未确认」里剔除"
new = ("CONFIRMED = {1294, 1346, 1153}   # 已确认：1294=清凝、1346=老君、1153=玄离")
if old in s:
    io.open(P, 'w', encoding='utf-8').write(s.replace(old, new))
    print('已更新清单脚本的已确认簇集合')

PY = r'C:\Users\curre\.conda\envs\copaw\python.exe'
for cmd in [['tools/util/cluster_stats.py'],
            ['tools/scratch/write_cluster_stats_report.py'],
            ['tools/scratch/write_sheet_index.py'],
            ['tools/util/render_truth_md.py'],
            ['tools/util/render_truth_final.py']]:
    r = subprocess.run([PY, '-u'] + cmd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = (r.stdout or '')
    print('\n### %s (rc=%d)' % (cmd[0], r.returncode))
    print(out[-1800:] if out else r.stderr[-600:])
