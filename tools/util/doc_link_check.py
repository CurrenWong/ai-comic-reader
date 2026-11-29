# -*- coding: utf-8 -*-
"""文档引用体检：所有 .md 里提到的路径/文件名，现在是否还存在？

判定顺序：
  1. 磁盘上存在 → OK
  2. 不存在，但**被 .gitignore 忽略** → 「本地专属资产」，不算错（公开仓库里本来就不该有）
  3. 不存在，且不是忽略项 → 真死引用
  4. 形如 `png/`、`heads_v2/v3`、`a、b` 这类**模式/复数写法** → 归到"叙述性引用"，不算错
"""
import io
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

MDS = []
for r, ds, fs in os.walk('.'):
    ds[:] = [d for d in ds if d not in ('.git', '_trash', '__pycache__',
                                        'node_modules', '.venv-cv')]
    for f in fs:
        if f.endswith('.md'):
            MDS.append(os.path.join(r, f).replace('\\', '/'))
print('扫描 %d 个 .md' % len(MDS))


def is_ignored(path):
    """路径是否被 .gitignore 忽略（= 本地专属资产）。"""
    r = subprocess.run(['git', 'check-ignore', '-q', '--no-index', path],
                       capture_output=True)
    return r.returncode == 0


CMD_WORDS = ('python', 'pip', 'bash', 'sh', 'git', 'node', 'npm', '值', '是/全对')


EXT = ('.py', '.md', '.html', '.json', '.jsonl', '.jpg', '.jpeg', '.png', '.txt',
       '.csv', '.xlsx', '.npy', '.npz', '.onnx', '.xml', '.zip', '.yaml', '.yml',
       '.ipynb', '.pdf', '.docx', '.sqlite')


def looks_like_path(t):
    """像文件路径才算候选：有已知扩展名，或以 / 结尾（目录）。"""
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
    return not looks_like_path(t)


# 反引号里的路径样 token 与 markdown 链接
tok = re.compile(r'`([^`\n]+)`')
link = re.compile(r'\]\(([^)\n]+)\)')
dead = {}
local_only = {}
narrative = 0
HISTORY_DOCS = ('docs/CLEANUP.md', 'data/_superseded/')
for p in MDS:
    pn = p.lstrip('./')
    if any(pn.startswith(h) or pn == h for h in HISTORY_DOCS):
        continue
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
        if hit:
            continue
        if looks_like_pattern(t2):
            narrative += 1
            continue
        if is_ignored(t2.lstrip('./')):
            local_only.setdefault(p, []).append(t2)
            continue
        dead.setdefault(p, []).append(t2)

print('\n=== 真死引用（该存在却不存在）===')
n = 0
for p, ts in dead.items():
    ts = sorted(set(ts))
    print('\n%s  （%d 条）' % (p, len(ts)))
    for t in ts:
        print('   %s' % t)
        n += 1
print('合计 %d 条真死引用' % n)
print('\n（另有 %d 条本地专属资产引用——被 .gitignore 忽略，公开仓库里本就不存在，不算错）'
      % sum(len(v) for v in local_only.values()))
print('（另有 %d 条叙述性引用（目录名/模式写法），不算错）' % narrative)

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
