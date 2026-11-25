# -*- coding: utf-8 -*-
"""文档引用体检：所有 .md 里提到的路径/文件名，现在是否还存在？
死引用 → 列出（并区分"应修"与"历史叙述"）。
"""
import io
import os
import re

os.chdir(r'D:\Project\AI_comic_reader')

MDS = []
for r, ds, fs in os.walk('.'):
    ds[:] = [d for d in ds if d not in ('.git', '_trash', '__pycache__',
                                        'node_modules', '.venv-cv')]
    for f in fs:
        if f.endswith('.md'):
            MDS.append(os.path.join(r, f).replace('\\', '/'))
print('扫描 %d 个 .md' % len(MDS))

# 反引号里的路径样 token 与 markdown 链接
tok = re.compile(r'`([^`\n]+)`')
link = re.compile(r'\]\(([^)\n]+)\)')
dead = {}
for p in MDS:
    s = io.open(p, encoding='utf-8', errors='replace').read()
    cands = []
    for m in tok.finditer(s):
        t = m.group(1).strip()
        if ('/' in t or '\\' in t) and '*' not in t and len(t) < 120:
            cands.append(t)
    for m in link.finditer(s):
        cands.append(m.group(1).strip())
    for t in cands:
        t2 = t.split()[0].rstrip('.,;:')
        if t2.startswith(('http', '#', 'mailto')):
            continue
        t2 = t2.replace('\\', '/')
        base = os.path.dirname(p)
        hit = (os.path.exists(t2) or os.path.exists(os.path.join(base, t2))
               or os.path.exists(os.path.join('tools/util', t2))
               or os.path.exists(os.path.join('tools/scratch', t2))
               or os.path.exists(os.path.join('tools/pipeline', t2)))
        if not hit:
            dead.setdefault(p, []).append(t2)

print('\n=== 死引用（文件里写了但磁盘上不存在）===')
n = 0
for p, ts in dead.items():
    ts = sorted(set(ts))
    print('\n%s  （%d 条）' % (p, len(ts)))
    for t in ts:
        print('   %s' % t)
        n += 1
print('\n合计 %d 条死引用' % n)

print('\n=== 特别检查：是否还引用已移走的东西 ===')
MOVED = ['头图聚类', '头图分族统计', '未知池排序', '未知角色候选', '名字线索', '角色卡',
         '流程抽查', '直给区抽查', '红框复核', '流程图', 'chars/img', 'chars/png',
         'truth_v2', 'truth_v3', 'truth_v4', 'chars/heads/', 'chars/gallery',
         'm1_run', 's4_bubbles', 'merge_final', 'final_persons', '人物档案',
         'repo_survey', 'cleanup_precheck']
for p in MDS:
    s = io.open(p, encoding='utf-8', errors='replace').read()
    hits = [m for m in MOVED if m in s]
    if hits:
        print('  %-30s %s' % (p, hits))

print('\n=== 文档覆盖检查：每个在用脚本都要有说明 ===')
repo = io.open('docs/REPO.md', encoding='utf-8').read()
pipe = io.open('docs/PIPELINE.md', encoding='utf-8').read()
miss = []
for f in sorted(os.listdir('tools/util')):
    if f.endswith('.py') and f not in repo:
        miss.append('tools/util/%s（应写进 docs/REPO.md 第二节）' % f)
for f in sorted(os.listdir('tools/pipeline')):
    # PIPELINE.md 里写的是不带 .py 的步名（step01_unpack）
    if f.endswith('.py') and f[:-3] not in pipe and f not in repo:
        miss.append('tools/pipeline/%s（应写进 docs/PIPELINE.md）' % f)
print('  没有文档说明的在用脚本：%d 个（0 为理想）' % len(miss))
for m in miss:
    print('    %s' % m)

print('\n=== 真值表数字是否被硬写进文档 ===')
# 不算"硬写"的文件：历史日志、归档、生成物、清理记录
SKIP_PAT = ('docs/CLEANUP.md', './README.md', 'docs/FINDINGS.md',
            'chars/真值表.md', 'tools/scratch/', 'data/_superseded/',
            'chars/README.md')
hits = 0
for p in MDS:
    if any(k in p for k in SKIP_PAT):
        continue
    s = io.open(p, encoding='utf-8', errors='replace').read()
    for pat in ['193 条', '清凝 83', '共 193']:
        if pat in s:
            hits += 1
            print('  %-28s 含「%s」（当前口径请指向 data/truth_final.json）' % (p, pat))
print('  命中 %d 处（0 为理想）' % hits)

