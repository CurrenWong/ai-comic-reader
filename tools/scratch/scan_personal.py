# -*- coding: utf-8 -*-
"""公开前最后扫描：跟踪文件里是否存在个人路径、令牌、内部 workspace 痕迹。"""
import io
import os
import re
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
raw = subprocess.run(['git', 'ls-files', '-z'], stdout=subprocess.PIPE).stdout
files = [f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f]

PATTERNS = {
    'Windows 用户名 curre': re.compile(r'curre', re.I),
    'workspace 路径 .copaw': re.compile(r'\.copaw'),
    '令牌样式': re.compile(r'(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})'),
    'API_KEY 赋值': re.compile(r'(DASHSCOPE_API_KEY|OPENAI_API_KEY|GITHUB_TOKEN)\s*[=:]\s*["\']?[A-Za-z0-9_\-]{10,}'),
    '邮箱': re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'),
    '本机绝对路径 D:\\': re.compile(r'D:\\Project'),
    'NAS 路径/主机': re.compile(r'192\.168\.'),
}
hits = {k: [] for k in PATTERNS}
for f in files:
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if not os.path.exists(p) or os.path.getsize(p) > 3 * 1048576:
        continue
    if not re.search(r'\.(py|md|json|jsonl|txt|yml|yaml|cfg|toml|env|sh|bat|ps1|svg|html)$',
                     f, re.I):
        continue
    try:
        t = io.open(p, encoding='utf-8', errors='replace').read()
    except Exception:
        continue
    for k, pat in PATTERNS.items():
        for m in pat.finditer(t):
            hits[k].append((f, t[:m.start()].count('\n') + 1, m.group(0)[:60]))

for k, v in hits.items():
    print('=== %s：%d 处 ===' % (k, len(v)))
    byfile = Counter(f for f, _, _ in v)
    for f, n in byfile.most_common(10):
        print('   %-40s %d' % (f, n))
    for f, ln, s in v[:4]:
        print('      %s:%d  %s' % (f, ln, s))
    print()
