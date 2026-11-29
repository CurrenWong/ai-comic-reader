# -*- coding: utf-8 -*-
"""列出脱敏后残留的个人痕迹，确认是不是误报（如 current 里的 curre）。"""
import io
import os
import re
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
raw = subprocess.run(['git', 'ls-files', '-z'], stdout=subprocess.PIPE).stdout
files = [f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f]
TEXT_EXT = ('.py', '.md', '.json', '.jsonl', '.txt', '.yml', '.yaml', '.cfg', '.toml',
            '.sh', '.bat', '.ps1', '.svg', '.html')
for pat, name in [(re.compile(r'curre'), 'curre'), (re.compile(r'\.copaw'), '.copaw'),
                  (re.compile(r'D:\\Project'), r'D:\Project')]:
    print('=== %s ===' % name)
    for f in files:
        if not f.lower().endswith(TEXT_EXT):
            continue
        p = os.path.join(ROOT, f.replace('/', os.sep))
        if not os.path.exists(p):
            continue
        t = io.open(p, encoding='utf-8', errors='replace').read()
        for m in pat.finditer(t):
            line = t[:m.start()].count('\n') + 1
            ctx = t[max(0, m.start() - 45):m.start() + 45].replace('\n', ' ')
            print('  %-44s :%d  …%s…' % (f, line, ctx))
    print()
