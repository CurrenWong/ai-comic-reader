# -*- coding: utf-8 -*-
"""第二遍清理：chars/ 与 data/ 里属于已作废体系的 md/csv/json 产物。"""
import io
import json
import os
import shutil
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
log = []


def mv(src, sub=''):
    if not os.path.exists(src):
        return
    dst = os.path.join('data/_superseded', sub, os.path.basename(src))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        base, ext = os.path.splitext(dst)
        dst = base + '-' + str(int(__import__('time').time())) + ext
    shutil.move(src, dst)
    log.append('归档 %s → %s' % (src, dst))


def rm(p):
    if not os.path.exists(p):
        return
    if os.path.isdir(p):
        sz = sum(os.path.getsize(os.path.join(r, f))
                 for r, _, fs in os.walk(p) for f in fs)
        shutil.rmtree(p)
    else:
        sz = os.path.getsize(p)
        os.remove(p)
    log.append('删除 %s（%.1f MB）' % (p, sz / 1024 / 1024))


# chars/ 下属于作废体系的东西
for f in ['人物真值表.csv', '人物真值表.md', '清理方案.md', '确认版对照.md',
          '人物_新体系.md', '人物档案.md', '命名表.csv', '命名表_属性.csv',
          '命名表_第2批.csv', '命名表_第3批.csv', 'heads_new']:
    p = os.path.join('chars', f)
    if os.path.exists(p):
        if os.path.isdir(p):
            mv(p, 'chars-legacy')
        else:
            mv(p, 'chars-legacy')

# data/ 下作废的真值表与备份
for f in ['names_k.json', 'names_k_files.json', 'names_k.json.bak-20261123-110517',
          'names_k.json.bak2-20261123-110602', 'names_k.json.bak3-20261123-110713',
          'head_names.json', 'final_persons.json']:
    p = os.path.join('data', f)
    if os.path.exists(p):
        mv(p, 'names_k')

# 恢复被误删的打桩模块（embed 脚本会用到）
r = subprocess.run(['git', 'checkout', '--', 'tools/util/stub_torchaudio.py'],
                   capture_output=True, text=True)
log.append('恢复 tools/util/stub_torchaudio.py：%s'
           % ('OK' if r.returncode == 0 else r.stderr.strip()[:80]))

# 其余残留备份
for f in ['data/user_names.json.bak-20261122-193047',
          'data/panels.jsonl.bak-20261122-193444']:
    if os.path.exists(f):
        mv(f, 'bak')

print('\n'.join(log) if log else '（无变更）')

print('\nchars/ 现在：%s' % sorted(os.listdir('chars')))
print('data/ 顶层：%s' % sorted(os.listdir('data')))
