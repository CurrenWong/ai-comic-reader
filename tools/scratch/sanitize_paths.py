# -*- coding: utf-8 -*-
"""公开前脱敏：把跟踪文本文件里的个人路径/内网地址换成通用占位符。

替换表（只动文本文件，不动二进制）：
  C:\\Users\\curre\\.copaw\\workspaces\\J6c4mu → %WORKSPACE%
  C:\\Users\\curre\\.conda\\envs\\copaw\\python.exe → python
  C:\\Users\\curre                              → %USERPROFILE%
  D:\\Project\\AI_comic_reader                  → %REPO%
  \\\\192.168.31.36\\Data\\copawdata             → %NAS%\\copawdata
  192.168.31.36                                → <nas-host>
"""
import io
import os
import re
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
raw = subprocess.run(['git', 'ls-files', '-z'], stdout=subprocess.PIPE).stdout
files = [f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f]

RULES = [
    (re.compile(r'C:\\Users\\curre\\\.copaw\\workspaces\\J6c4mu'), '%WORKSPACE%'),
    (re.compile(r'C:\\Users\\curre\\\.conda\\envs\\copaw\\python\.exe'), 'python'),
    (re.compile(r'C:\\Users\\curre'), '%USERPROFILE%'),
    (re.compile(r'D:\\Project\\AI_comic_reader'), '%REPO%'),
    (re.compile(r'\\\\192\.168\.31\.36\\Data\\copawdata'), r'%NAS%\\copawdata'),
    (re.compile(r'192\.168\.31\.36'), '<nas-host>'),
    (re.compile(r'D:/Project/AI_comic_reader'), '%REPO%'),
]
TEXT_EXT = ('.py', '.md', '.json', '.jsonl', '.txt', '.yml', '.yaml', '.cfg', '.toml',
            '.sh', '.bat', '.ps1', '.svg', '.html')
changed = Counter()
touched = 0
for f in files:
    if not f.lower().endswith(TEXT_EXT):
        continue
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if not os.path.exists(p):
        continue
    t = io.open(p, encoding='utf-8', errors='replace').read()
    new = t
    for pat, rep in RULES:
        new, n = pat.subn(rep, new)
        if n:
            changed[f] += n
    if new != t:
        io.open(p, 'w', encoding='utf-8').write(new)
        touched += 1
print('脱敏：改动 %d 个文件，共 %d 处' % (touched, sum(changed.values())))
for f, n in changed.most_common(12):
    print('   %-46s %d' % (f, n))
print('\n复查：')
for pat, name in [(re.compile(r'curre'), 'curre'), (re.compile(r'\.copaw'), '.copaw'),
                  (re.compile(r'D:\\Project'), r'D:\\Project'),
                  (re.compile(r'192\.168\.'), '192.168.')]:
    hit = 0
    for f in files:
        if not f.lower().endswith(TEXT_EXT):
            continue
        p = os.path.join(ROOT, f.replace('/', os.sep))
        if os.path.exists(p):
            hit += len(pat.findall(io.open(p, encoding='utf-8', errors='replace').read()))
    print('   %-14s 剩余 %d 处' % (name, hit))
