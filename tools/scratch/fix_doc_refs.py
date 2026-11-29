# -*- coding: utf-8 -*-
"""修文档里的历史脚本引用：tools/util/X.py 不存在但 tools/scratch/X.py 存在 → 改指新位置。

同时给 doc_link_check 加"命令行词"白名单，避免把 `python xxx.py` 里的 python 误判成路径。
"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

DOCS = []
for r, ds, fs in os.walk('docs'):
    ds[:] = [d for d in ds if d != '__pycache__']
    for f in fs:
        if f.endswith('.md'):
            DOCS.append(os.path.join(r, f).replace('\\', '/'))
DOCS += ['./README.md', './AGENTS.md', './chars/README.md']

pat = re.compile(r'tools/util/([A-Za-z0-9_\.]+\.py)')
fixed_total = 0
for p in DOCS:
    if not os.path.exists(p):
        continue
    s = io.open(p, encoding='utf-8').read()
    moved = {}

    def rep(m):
        global fixed_total
        name = m.group(1)
        if os.path.exists(os.path.join('tools/util', name)):
            return m.group(0)
        if os.path.exists(os.path.join('tools/scratch', name)):
            moved[name] = True
            return 'tools/scratch/' + name
        return m.group(0)

    new = pat.sub(rep, s)
    if new != s:
        io.open(p, 'w', encoding='utf-8').write(new)
        fixed_total += len(moved)
        print('  %-34s 改指 %d 个已归档脚本' % (p, len(moved)))
print('共改指 %d 处' % fixed_total)

# 给 doc_link_check 加命令行词白名单
p = 'tools/util/doc_link_check.py'
s = io.open(p, encoding='utf-8').read()
old = """def looks_like_pattern(t):
    return ('|' in t or '、' in t or '…' in t or t.endswith('/')
            or '..' in t or t.startswith(('./', '../')) or ' ' in t.strip())"""
new = """CMD_WORDS = ('python', 'pip', 'bash', 'sh', 'git', 'node', 'npm', '值', '是/全对')


def looks_like_pattern(t):
    if t.split('/')[0] in CMD_WORDS:
        return True
    if '<' in t or '>' in t:
        return True
    return ('|' in t or '、' in t or '…' in t or t.endswith('/')
            or '..' in t or t.startswith(('./', '../')) or ' ' in t.strip())"""
if old in s:
    io.open(p, 'w', encoding='utf-8').write(s.replace(old, new))
    print('doc_link_check：已加命令行词/占位符白名单')
else:
    print('doc_link_check：未匹配到待改片段（跳过）')
