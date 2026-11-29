# -*- coding: utf-8 -*-
"""把 tools/ 里硬编码的 os.chdir(r'D:\\Project\\AI_comic_reader') 改成按脚本位置推导 ROOT。

原则：脚本自定位根目录 → 克隆到任何机器都能跑（公开仓库的基本要求）。
不动字体/浏览器/模型缓存等系统路径（那些有 fallback，且仅本机渲染用）。
"""
import io
import os
import re
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
OLD = "os.chdir(r'D:\\Project\\AI_comic_reader')"
pat = re.compile(re.escape(OLD) + r"|os\.chdir\(\s*r?[\"']D:[\\\\/]Project[\\\\/]AI_comic_reader[\"']\s*\)")

changed, skipped = [], []
for d in ['tools/util', 'tools/pipeline', 'tools/scratch']:
    if not os.path.isdir(d):
        continue
    for f in sorted(os.listdir(d)):
        if not f.endswith('.py'):
            continue
        p = os.path.join(d, f)
        t = io.open(p, encoding='utf-8').read()
        if not pat.search(t):
            continue
        has_root = re.search(r'^ROOT\s*=', t, re.M)
        if has_root:
            new = pat.sub('os.chdir(ROOT)', t)
            # 确认 ROOT 定义在 chdir 之前
            m = re.search(r'^ROOT\s*=', t, re.M)
            c = t.index('os.chdir(ROOT)')
            if m.start() > c:
                skipped.append((p, 'ROOT 定义在 chdir 之后'))
                continue
        else:
            new = pat.sub(
                "ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
                "os.chdir(ROOT)", t)
        if new != t:
            io.open(p, 'w', encoding='utf-8').write(new)
            changed.append(p)

print('已改 %d 个脚本：' % len(changed))
for c in changed:
    print('   ', c)
if skipped:
    print('跳过 %d 个：' % len(skipped))
    for s in skipped:
        print('   ', s)

# 语法自检
bad = []
for d in ['tools/util', 'tools/pipeline', 'tools/scratch']:
    for f in sorted(os.listdir(d)):
        if f.endswith('.py'):
            p = os.path.join(d, f)
            r = subprocess.run(['C:\\Users\\curre\\.conda\\envs\\copaw\\python.exe', '-m',
                                'py_compile', p], capture_output=True, text=True)
            if r.returncode != 0:
                bad.append((p, (r.stderr or '').strip().splitlines()[-1:]))
print('\n语法自检：失败 %d 个' % len(bad))
for b in bad:
    print('   ', b)
