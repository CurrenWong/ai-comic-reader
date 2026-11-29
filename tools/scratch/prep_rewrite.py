# -*- coding: utf-8 -*-
"""重写历史前的安全准备：① 全量 bundle 备份 ② 未跟踪 bak 文件移入 _trash（可恢复）。"""
import io
import os
import shutil
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
BK = r'D:\Project\_backup'
os.makedirs(BK, exist_ok=True)

print('=== ① 全量备份 bundle ===')
bundle = os.path.join(BK, 'ai-comic-reader-before-rewrite.bundle')
r = subprocess.run(['git', 'bundle', 'create', bundle, '--all'], capture_output=True,
                   text=True, encoding='utf-8', errors='replace')
print('  rc=%s %s' % (r.returncode, (r.stderr or '').strip()[:200]))
if os.path.exists(bundle):
    print('  %s（%.1f MB）' % (bundle, os.path.getsize(bundle) / 1048576))
    r2 = subprocess.run(['git', 'bundle', 'verify', bundle], capture_output=True, text=True,
                        encoding='utf-8', errors='replace')
    print('  校验：%s' % (r2.stdout or r2.stderr).strip().splitlines()[0][:120])

print('\n=== ② 未跟踪 bak 文件移入 _trash/2026-11-29/ ===')
trash = os.path.join('_trash', '2026-11-29', 'bak_files')
os.makedirs(trash, exist_ok=True)
moved = []
for rel in ['data/tmp/heads_v4.jsonl.bak_before_tm',
            'data/tmp/interp5c/d_layer.json.bak_before_recalc',
            'data/tmp/interp5c/d_layer.json.bak_policyB',
            'data/tmp/interp5c/stat.json.bak_before_recalc']:
    if os.path.exists(rel):
        dst = os.path.join(trash, os.path.basename(rel))
        shutil.move(rel, dst)
        moved.append((rel, dst))
        print('   %s → %s' % (rel, dst))
print('   共移动 %d 个' % len(moved))

print('\n=== ③ 记录重写前状态（用于事后比对）===')
r = subprocess.run(['git', 'rev-list', '--count', 'HEAD'], capture_output=True, text=True)
print('   提交数 %s' % r.stdout.strip())
r = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True)
print('   HEAD %s' % r.stdout.strip())
r = subprocess.run(['git', 'log', '--format=%an <%ae>'], capture_output=True, text=True,
                   encoding='utf-8', errors='replace')
authors = sorted(set(r.stdout.splitlines()))
print('   作者集合：')
for a in authors:
    print('     %s' % a)
