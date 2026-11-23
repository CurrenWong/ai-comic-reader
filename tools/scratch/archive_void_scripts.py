# -*- coding: utf-8 -*-
"""清理：把仍依赖「已作废真值表」的脚本归档到 tools/scratch/，并把两个还在用的
可视化脚本改成读 data/truth_final.json。
"""
import io
import os
import shutil

os.chdir(r'D:\Project\AI_comic_reader')

VOID_PAT = ('names_k.json', 'names_k_files.json', 'truth_v2', 'truth_v3', 'truth_seeds')
KEEP = {'make_truth_final.py', 'four_people_img.py', 'emb_report.py'}

moved = []
util = 'tools/util'
for f in sorted(os.listdir(util)):
    if not f.endswith('.py') or f in KEEP:
        continue
    s = io.open(os.path.join(util, f), encoding='utf-8', errors='ignore').read()
    if any(p in s for p in VOID_PAT):
        shutil.move(os.path.join(util, f), os.path.join('tools/scratch', f))
        moved.append(f)
print('归档 %d 个依赖作废表的脚本：' % len(moved))
print('  ' + '、'.join(moved))

# 让保留下来的两个脚本改读唯一真值表
f = 'tools/util/four_people_img.py'
s = io.open(f, encoding='utf-8').read()
s = s.replace("""pf = json.load(open('data/names_k_files.json', encoding='utf-8'))""",
              """_tf = json.load(open('data/truth_final.json', encoding='utf-8'))
pf = {k: v['files'] for k, v in _tf['person'].items()}""")
s = s.replace("""    fs = pf.get(person, [])""", """    fs = pf.get(person, [])""")
io.open(f, 'w', encoding='utf-8').write(s)
print('four_people_img.py → 改读 data/truth_final.json')

f = 'tools/util/emb_report.py'
s = io.open(f, encoding='utf-8').read()
s = s.replace("""pf = json.load(open('data/names_k_files.json', encoding='utf-8'))""",
              """_tf = json.load(open('data/truth_final.json', encoding='utf-8'))
pf = {k: v['files'] for k, v in _tf['person'].items()}""")
io.open(f, 'w', encoding='utf-8').write(s)
print('emb_report.py → 改读 data/truth_final.json')

# 说明
with io.open('tools/scratch/README.md', 'a', encoding='utf-8') as fh:
    fh.write('\n## 依赖已作废真值表的脚本（2026-11-23 归档）\n\n')
    fh.write('唯一真值表改为 `data/truth_final.json`（34 条）后，'
             '以下脚本不再维护，勿再运行：\n\n')
    for m in moved:
        fh.write('- %s\n' % m)
print('\ntools/util 现存脚本：')
for f in sorted(os.listdir(util)):
    if f.endswith('.py'):
        print('  ' + f)
