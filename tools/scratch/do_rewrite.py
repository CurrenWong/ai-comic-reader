# -*- coding: utf-8 -*-
"""重写历史：① 从全部历史里移除 5 个 .bak 文件 ② 作者统一为 CurrenWong <noreply>。

用 git-filter-repo（比 filter-branch 安全）。运行前已做全量 bundle 备份。
"""
import os
import shutil
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

BAK = [
    'data/_superseded/bak/panels.jsonl.bak-20261122-193444',
    'data/_superseded/bak/user_names.json.bak-20261122-193047',
    'data/_superseded/names_k/names_k.json.bak-20261123-110517',
    'data/_superseded/names_k/names_k.json.bak2-20261123-110602',
    'data/_superseded/names_k/names_k.json.bak3-20261123-110713',
]
keep = os.path.join('_trash', '2026-11-29', 'bak_files', 'history_removed')
os.makedirs(keep, exist_ok=True)
for b in BAK:
    if os.path.exists(b):
        shutil.copy2(b, os.path.join(keep, os.path.basename(b)))
print('已留档 %d 个待移除文件 → %s' % (len(BAK), keep))

args = ['git', 'filter-repo', '--force']
for b in BAK:
    args += ['--path', b]
args += ['--invert-paths',
         '--name-callback', "return name.replace(b'curre', b'CurrenWong')",
         '--email-callback',
         "return email.replace(b'curre@local', b'CurrenWong@users.noreply.github.com')"]
print('\n执行：git filter-repo（移除 %d 个路径 + 改写作者）…' % len(BAK))
r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
print('  rc=%s' % r.returncode)
for line in ((r.stdout or '') + (r.stderr or '')).strip().splitlines()[:25]:
    print('   |', line[:150])

# filter-repo 会移除 origin，重新加回
r = subprocess.run(['git', 'remote', 'add', 'origin',
                    'https://github.com/CurrenWong/ai-comic-reader.git'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
print('\n重新添加 origin：rc=%s' % r.returncode)
print(subprocess.run(['git', 'remote', '-v'], capture_output=True, text=True,
                     encoding='utf-8').stdout.strip())

print('\n=== 重写后核对 ===')
print('提交数 %s' % subprocess.run(['git', 'rev-list', '--count', 'HEAD'],
                                   capture_output=True, text=True).stdout.strip())
print('HEAD    %s' % subprocess.run(['git', 'rev-parse', 'HEAD'],
                                    capture_output=True, text=True).stdout.strip())
au = subprocess.run(['git', 'log', '--format=%an <%ae> | %cn <%ce>'], capture_output=True,
                    text=True, encoding='utf-8', errors='replace').stdout
print('作者/提交者集合：')
for a in sorted(set(au.splitlines())):
    print('   %s' % a)
print('\n历史里是否还有 bak 路径：')
left = []
for b in BAK:
    r = subprocess.run(['git', 'log', '--all', '--oneline', '--', b],
                       capture_output=True, text=True, encoding='utf-8')
    if r.stdout.strip():
        left.append(b)
print('   剩余 %d 个（应为 0）%s' % (len(left), left if left else ''))
print('\n当前工作树里是否还有这些文件：')
for b in BAK:
    print('   %-58s %s' % (b, '仍在' if os.path.exists(b) else '已移除'))
print('\n文件数 %d' % len(subprocess.run(['git', 'ls-files'], capture_output=True,
                                          text=True).stdout.splitlines()))
