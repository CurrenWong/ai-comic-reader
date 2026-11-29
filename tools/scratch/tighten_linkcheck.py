# -*- coding: utf-8 -*-
"""收尾：① 判定规则收紧为"像文件路径"（有扩展名或以 / 结尾）；② 修最后几处真死引用。

历史日志类文档（docs/CLEANUP.md）允许保留"已删除文件"的记述，不计入死引用。
"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

# ---------- ① doc_link_check 规则收紧 ----------
p = 'tools/util/doc_link_check.py'
s = io.open(p, encoding='utf-8').read()
old = """def looks_like_pattern(t):
    if t.split('/')[0] in CMD_WORDS:
        return True
    if '<' in t or '>' in t:
        return True
    return ('|' in t or '、' in t or '…' in t or t.endswith('/')
            or '..' in t or t.startswith(('./', '../')) or ' ' in t.strip())"""
new = """EXT = ('.py', '.md', '.html', '.json', '.jsonl', '.jpg', '.jpeg', '.png', '.txt',
       '.csv', '.xlsx', '.npy', '.npz', '.onnx', '.xml', '.zip', '.yaml', '.yml',
       '.ipynb', '.pdf', '.docx', '.sqlite')


def looks_like_path(t):
    \"\"\"像文件路径才算候选：有已知扩展名，或以 / 结尾（目录）。\"\"\"
    if t.split('/')[0] in CMD_WORDS:
        return False
    if '<' in t or '>' in t or '|' in t or '、' in t or '…' in t:
        return False
    if t.endswith('/'):
        return True
    if '..' in t or t.startswith(('./', '../')) or ' ' in t.strip():
        return False
    return t.lower().endswith(EXT)


def looks_like_pattern(t):
    return not looks_like_path(t)"""
assert old in s, '未匹配到 looks_like_pattern'
s = s.replace(old, new)
# 历史日志不计入死引用
old2 = """for p in MDS:
    s = io.open(p, encoding='utf-8', errors='replace').read()
    cands = []"""
new2 = """HISTORY_DOCS = ('docs/CLEANUP.md', 'data/_superseded/')
for p in MDS:
    if any(p.startswith(h) or p == h for h in HISTORY_DOCS):
        continue
    s = io.open(p, encoding='utf-8', errors='replace').read()
    cands = []"""
assert old2 in s
s = s.replace(old2, new2)
io.open(p, 'w', encoding='utf-8').write(s)
print('doc_link_check：规则已收紧（只认像文件路径的引用）+ 历史日志跳过')

# ---------- ② 修最后几处真死引用 ----------
FIX = {
    'docs/FINDINGS.md': [
        ('tools/util/audit_coords.py', '`audit_coords.py`（脚本已删）'),
        ('tools/util/diag_coord.py', '`diag_coord.py`（脚本已删）'),
        ('tools/util/draw_boxes.py', '`draw_boxes.py`（脚本已删）'),
        ('chars/剔除核对页.html', '`剔除核对页.html`（该页已不再产出）'),
    ],
    'docs/PIPELINE.md': [
        ('tools/util/stats.py', '`stats.py`（脚本已删）'),
    ],
}
for f, pairs in FIX.items():
    s = io.open(f, encoding='utf-8').read()
    n = 0
    for a, b in pairs:
        if a in s:
            s = s.replace('`%s`' % a, b).replace(a, b)
            n += 1
    if n:
        io.open(f, 'w', encoding='utf-8').write(s)
        print('  %-24s 修 %d 处' % (f, n))
