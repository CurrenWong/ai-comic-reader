# -*- coding: utf-8 -*-
"""发布前审计：远程、体积、最大的跟踪文件、敏感/版权素材、密钥痕迹。"""
import io
import json
import os
import re
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)


def git(*a):
    return subprocess.run(['git'] + list(a), capture_output=True, text=True,
                          encoding='utf-8', errors='replace').stdout.strip()


print('=== 远程 ===')
print(git('remote', '-v') or '（无远程）')
print('\n=== 分支/提交 ===')
print(git('branch', '--show-current'), '| 提交数', git('rev-list', '--count', 'HEAD'))
print('\n=== .git 体积 ===')
out = git('count-objects', '-vH')
print(out)
tracked = git('ls-files').splitlines()
print('跟踪文件数:', len(tracked))
sizes = []
for f in tracked:
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if os.path.exists(p):
        sizes.append((os.path.getsize(p), f))
sizes.sort(reverse=True)
print('\n=== 最大的 20 个跟踪文件 ===')
for s, f in sizes[:20]:
    print('  %8.2f MB  %s' % (s / 1048576, f))
print('\n跟踪文件合计: %.1f MB' % (sum(s for s, _ in sizes) / 1048576))

print('\n=== 按目录聚合（跟踪文件体积 Top 15）===')
agg = Counter()
for s, f in sizes:
    key = f.split('/')[0] if '/' in f else '(根目录)'
    agg[key] += s
for k, v in agg.most_common(15):
    print('  %8.1f MB  %s' % (v / 1048576, k))

print('\n=== 版权素材：漫画页/图片是否被跟踪 ===')
imgs = [f for f in tracked if re.search(r'\.(jpe?g|png|webp|gif)$', f, re.I)]
pages = [f for f in imgs if f.startswith(('pages/', 'images/'))]
print('  图片类跟踪文件 %d 个，其中漫画页 %d 个' % (len(imgs), len(pages)))
print('  例：', pages[:5] if pages else '无')

print('\n=== 密钥痕迹（跟踪文件内）===')
PAT = re.compile(r'(sk-[A-Za-z0-9]{16,}|api[_-]?key\s*=\s*["\'][A-Za-z0-9_\-]{12,}'
                 r'|DASHSCOPE_API_KEY\s*=\s*\S+|AKIA[0-9A-Z]{16})', re.I)
hits = []
for f in tracked:
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if not os.path.exists(p) or os.path.getsize(p) > 4 * 1048576:
        continue
    if not re.search(r'\.(py|md|json|jsonl|txt|yml|yaml|ini|cfg|toml|env|sh|bat|ps1)$', f, re.I):
        continue
    try:
        t = io.open(p, encoding='utf-8', errors='replace').read()
    except Exception:
        continue
    for m in PAT.finditer(t):
        line = t[:m.start()].count('\n') + 1
        hits.append((f, line, m.group(0)[:40]))
print('  命中 %d 处' % len(hits))
for h in hits[:10]:
    print('   ', h)

print('\n=== 未跟踪但磁盘上很大的目录（可能被误提交）===')
for d in ['_trash', 'models', '.venv-cv', 'data/tmp', 'chars/temp']:
    if os.path.isdir(d):
        tot = 0
        n = 0
        for dp, _, fs in os.walk(d):
            for x in fs:
                fp = os.path.join(dp, x)
                try:
                    tot += os.path.getsize(fp)
                    n += 1
                except Exception:
                    pass
        print('  %-14s %7.1f MB / %d 文件  已被跟踪: %s'
              % (d, tot / 1048576, n, '是' if git('ls-files', d) else '否'))
