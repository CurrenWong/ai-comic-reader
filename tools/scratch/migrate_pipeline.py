# -*- coding: utf-8 -*-
"""把解读流水线的正式脚本从 tools/scratch 提升到 tools/interp/，并统一 ROOT 派生路径；
   把口径A之前的旧 zip 归入 _stale_preA/。旧脚本一律 git mv（保留历史），不做删除。
"""
import io
import os
import shutil
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')
ROOT = os.getcwd()
MOVES = [
    # 正式流水线（tools/interp/）
    ('tools/scratch/run_pages5_full.py', 'tools/interp/run_pages.py'),
    ('tools/scratch/recompute_d2.py', 'tools/interp/recalc_match.py'),
    ('tools/scratch/apply_policy_A.py', 'tools/interp/apply_policy.py'),
    ('tools/scratch/interp5_box_v2.py', 'tools/interp/render_sheets.py'),
    ('tools/scratch/interp5_report.py', 'tools/interp/render_report.py'),
    ('tools/scratch/ph_compare.py', 'tools/interp/render_ph_compare.py'),
    ('tools/scratch/fix_head_pages.py', 'tools/interp/locate_heads_tm.py'),
    ('tools/scratch/update_stat_from_dlayer.py', 'tools/interp/update_stat.py'),
    ('tools/scratch/pack_current2.py', 'tools/interp/pack.py'),
    ('tools/scratch/verify_zip_fresh.py', 'tools/interp/verify_zip.py'),
    ('tools/scratch/explain_ph_full.py', 'tools/interp/inspect_ph.py'),
    ('tools/scratch/check_owners.py', 'tools/interp/inspect_owners.py'),
    ('tools/scratch/show_labels.py', 'tools/interp/inspect_labels.py'),
]
os.makedirs('tools/interp', exist_ok=True)
HEADER = ('ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n'
          'os.chdir(ROOT)\n')
STALE = [('data/tmp/interp5c/五页解读_完整重跑.zip', 'data/tmp/interp5c/_stale_preA/'),
         ('data/tmp/interp5c/五页解读框版v2.zip', 'data/tmp/interp5c/_stale_preA/'),
         ('data/tmp/interp5c/五页解读框版v3.zip', 'data/tmp/interp5c/_stale_preA/'),
         ('data/tmp/interp5c/补切头_抽查_18个.jpg', 'data/tmp/interp5c/_stale_preA/'),
         ('data/tmp/interp5c/五页解读框版v4.zip', 'data/tmp/interp5c/_superseded/'),
         ('data/tmp/interp5c/五页解读框版v5.zip', 'data/tmp/interp5c/_superseded/'),
         ('data/tmp/interp5c/五页解读框版v6.zip', 'data/tmp/interp5c/_superseded/')]

for old, new in MOVES:
    if not os.path.exists(old):
        print('  跳过（不存在）: %s' % old)
        continue
    d = os.path.dirname(new)
    if d and not os.path.exists(d):
        os.makedirs(d)
    subprocess.run(['git', 'mv', old, new], check=False)
    if not os.path.exists(new):  # git mv 失败则退回普通移动
        shutil.move(old, new)
    print('  移动 %s -> %s' % (old, new))

for old, new in STALE:
    if os.path.exists(old):
        os.makedirs(new, exist_ok=True)
        subprocess.run(['git', 'mv', old, os.path.join(new, os.path.basename(old))], check=False)
        print('  归档 %s -> %s' % (old, new))

# 统一路径：把硬编码的 chdir 换成 ROOT 派生，并补上缺失的 import os
for _, new in MOVES:
    if not os.path.exists(new):
        continue
    s = io.open(new, encoding='utf-8').read()
    changed = False
    for pat in ['os.chdir(r"D:\\Project\\AI_comic_reader")',
                "os.chdir(r'D:\\Project\\AI_comic_reader')"]:
        if pat in s:
            s = s.replace(pat, HEADER.rstrip('\n'))
            changed = True
    if HEADER.strip() not in s and 'ROOT = os.path.dirname' not in s:
        # 没有硬编码 chdir 的（如按 argv 操作当前目录）也补上 ROOT 一样的行为
        if s.startswith('# -*- coding: utf-8 -*-'):
            s = s.replace('# -*- coding: utf-8 -*-\n',
                          '# -*- coding: utf-8 -*-\n' + HEADER, 1)
            changed = True
    if 'import os' not in s.split('\n\n')[0] and 'import os' not in s[:600]:
        s = s.replace('import io\n', 'import io\nimport os\n', 1)
        changed = True
    if changed:
        io.open(new, 'w', encoding='utf-8').write(s)
        print('  改路径: %s' % new)
print('完成')
