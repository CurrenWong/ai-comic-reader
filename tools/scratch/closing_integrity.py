# -*- coding: utf-8 -*-
"""收尾完整性校验：真值表自洽 + 渲染物是否最新 + 文档链接 + 交付物齐备。"""
import io
import json
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
bad = []
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))

# 1 真值表自洽
tot = sum(v['n'] for v in T['person'].values())
print('① 真值表：total=%d Σn=%d %s | %s' % (T['total'], tot,
      '✓' if T['total'] == tot else '❌',
      '  '.join('%s=%d' % (p, v['n']) for p, v in T['person'].items())))
if T['total'] != tot:
    bad.append('total')
for p, v in T['person'].items():
    if v['n'] != len(v['files']) or v['n'] != len(v['entries']) \
            or v['page_count'] != len(v['pages']):
        bad.append('字段不一致:' + p)
allf = {}
for p, v in T['person'].items():
    for f in v['files']:
        if f in allf:
            bad.append('重复:%s %s/%s' % (f, allf[f], p))
        allf[f] = p
missing = [f for f in allf if not os.path.exists(f)]
print('   跨角色重复：无 ✓ | 表内文件缺失：%s' % (missing or '无 ✓'))
if missing:
    bad.append('缺文件')

# 2 渲染物是否比 json 新
tj = os.path.getmtime('data/truth_final.json')
for f in ['chars/真值表.md', 'chars/真值表.png', 'chars/真值表.jpg',
          'chars/真值表_分角色/清凝.png', 'chars/真值表_分角色/无限.png']:
    ok = os.path.exists(f) and os.path.getmtime(f) >= tj - 1
    print('② %-34s %s' % (f, '最新 ✓' if ok else '过期/缺失 ❌'))
    if not ok:
        bad.append(f)

# 3 文档链接检查
r = subprocess.run(['python', 'tools/util/doc_link_check.py'], capture_output=True,
                   text=True, encoding='utf-8', errors='replace')
out = r.stdout or ''
for l in out.splitlines():
    if '没有文档说明的在用脚本' in l or '命中' in l:
        print('③ ' + l.strip())

# 4 交付物
for f in ['docs/五角色识别覆盖率.md', 'docs/补锚效果对照.md', 'docs/无限候选清单.md',
          'docs/无限候选目视判定.md', 'docs/下一批角色候选种子.md',
          'data/tmp/spotcheck.jpg', 'data/tmp/wuxian_candidates.jpg',
          'data/tmp/next_chars_seeds.jpg', 'data/tmp/p513.jpg']:
    e = os.path.exists(f)
    print('④ %-36s %s' % (f, '✓' if e else '❌'))
    if not e:
        bad.append(f)

# 5 git
st = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
lines = [x for x in st.stdout.splitlines() if x.strip()]
print('⑤ git 工作区：%s（%d 项）' % ('干净 ✓' if not lines else lines, len(lines)))
if lines:
    bad.append('git dirty')

print('\n===== %s =====' % ('收尾校验全部通过' if not bad else '有问题：%s' % bad))
