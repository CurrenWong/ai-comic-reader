# -*- coding: utf-8 -*-
"""第二轮历史重写：用 path-glob 把**所有历史路径变体**的 .bak 文件清干净。

（第一轮只按"当前路径"移除，漏了归档前的老路径。）
先把只在历史里存在的 truth_final.json.bak_明王前 抽出来留档。
"""
import os
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
keep = os.path.join('_trash', '2026-11-29', 'bak_files', 'history_removed')


def g(*a, **kw):
    return subprocess.run(['git'] + list(a), capture_output=True, text=True,
                          encoding='utf-8', errors='replace', **kw).stdout


print('=== ① 从历史里抽出 truth_final.json.bak_明王前 ===')
for rev in ['529db2e~1', 'bd4473f']:
    out = subprocess.run(['git', 'show', '%s:data/truth_final.json.bak_明王前' % rev],
                         capture_output=True)
    if out.returncode == 0 and out.stdout:
        os.makedirs(keep, exist_ok=True)
        p = os.path.join(keep, 'truth_final.json.bak_mingwang_before')
        open(p, 'wb').write(out.stdout)
        print('   已留档 %s（%d 字节，来自 %s）' % (p, len(out.stdout), rev))
        break
else:
    print('   未能抽出（跳过，内容随历史一同移除）')

print('\n=== ② 重写：清掉所有路径变体的 .bak ===')
args = ['git', 'filter-repo', '--force', '--path-glob', '*.bak*', '--invert-paths']
r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
print('   rc=%s' % r.returncode)
for line in ((r.stdout or '') + (r.stderr or '')).strip().splitlines()[:14]:
    print('    |', line[:140])

subprocess.run(['git', 'remote', 'add', 'origin',
                'https://github.com/CurrenWong/ai-comic-reader.git'], capture_output=True)
subprocess.run(['git', 'branch', '--set-upstream-to=origin/main', 'main'],
               capture_output=True)

print('\n=== ③ 核对 ===')
print('   提交数 %s' % g('rev-list', '--count', 'HEAD').strip())
print('   文件数 %d' % len(g('ls-files').splitlines()))
au = set(g('log', '--format=%an <%ae>', '-n', '400').splitlines())
print('   作者集合 %s' % sorted(au))
names = [l.strip() for l in g('log', '--all', '--pretty=format:', '--name-only').splitlines()]
left = sorted({n for n in names if '.bak' in n.lower()})
print('   历史里残留 .bak 路径：%d 个 %s' % (len(left), left[:6]))
print('   log -- "*.bak*" 命中：%s' % (g('log', '--all', '--oneline', '--', '*.bak*').strip()
                                       or '无 ✅'))
print('   当前树里含 bak 的名字：%s' % (g('ls-files', '*bak*').strip() or '无 ✅'))
