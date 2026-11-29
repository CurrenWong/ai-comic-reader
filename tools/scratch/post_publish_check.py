# -*- coding: utf-8 -*-
"""发布后终验：从 GitHub 真克隆，验证访客拿到的仓库可用、自洽、无版权素材。"""
import io
import os
import shutil
import subprocess

PY = r'C:\Users\curre\.conda\envs\copaw\python.exe'
URL = 'https://github.com/CurrenWong/ai-comic-reader.git'
DEST = os.path.join(os.environ.get('TEMP', '.'), '_gh_clone_check')


def run(cmd, cwd=None, timeout=1200):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


print('=== 1. 仓库页可访问性 ===')
rc, out = run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code}', URL.replace('.git', '')])
print('  HTTP %s（200 = 公开可访问）' % out)

print('\n=== 2. 从 GitHub 克隆 ===')
shutil.rmtree(DEST, ignore_errors=True)
rc, out = run(['git', 'clone', '--quiet', '--depth', '1', URL, DEST], timeout=900)
print('  rc=%s %s' % (rc, out[:200]))
if rc != 0:
    raise SystemExit('克隆失败')
tot = sum(os.path.getsize(os.path.join(dp, f))
          for dp, _, fs in os.walk(DEST) for f in fs)
print('  浅克隆体积 %.1f MB' % (tot / 1048576))
rc, out = run(['git', '-C', DEST, 'log', '--oneline', '-1'])
print('  HEAD: %s' % out)
rc, out = run(['git', '-C', DEST, 'log', '--oneline'])
print('  浅克隆提交数: %d' % len(out.splitlines()))

print('\n=== 3. 访客能不能跑（语法 + 真值表重生成 + 文档体检）===')
bad = []
n = 0
for d in ('tools/util', 'tools/pipeline'):
    for f in sorted(os.listdir(os.path.join(DEST, d))):
        if f.endswith('.py'):
            n += 1
            rc, o = run([PY, '-m', 'py_compile', os.path.join(DEST, d, f)])
            if rc != 0:
                bad.append(d + '/' + f)
print('  脚本 %d 个，语法失败 %d 个' % (n, len(bad)))
md = os.path.join(DEST, 'chars', '真值表.md')
before = io.open(md, encoding='utf-8').read()
rc, o = run([PY, 'tools/util/render_truth_md.py'], cwd=DEST)
after = io.open(md, encoding='utf-8').read()
print('  真值表重生成 rc=%s ｜ 与远端版本%s' % (rc, '一致 ✅' if before == after else '不一致 ⚠️'))
rc, o = run([PY, 'tools/util/doc_link_check.py'], cwd=DEST)
for l in o.splitlines():
    if '真死引用' in l or '没有文档说明' in l:
        print('  ', l.strip())

print('\n=== 4. 版权素材终检（含浅克隆全树）===')
hits = []
for dp, dn, fs in os.walk(DEST):
    if '.git' in dp:
        continue
    for f in fs:
        rel = os.path.relpath(os.path.join(dp, f), DEST).replace('\\', '/')
        if rel.startswith(('pages/', 'chars/heads', 'chars/temp', 'data/refs/', 'src/')) \
                or rel.lower().endswith(('.onnx', '.pt', '.pth', '.safetensors')):
            hits.append(rel)
print('  命中 %d 个（应为 0）%s' % (len(hits), hits[:5] if hits else ''))

print('\n=== 5. README 里的图片在远端是否都在 ===')
rd = io.open(os.path.join(DEST, 'README.md'), encoding='utf-8').read()
import re
for m in re.finditer(r'!\[[^\]]*\]\(([^)]+)\)', rd):
    p = os.path.join(DEST, m.group(1))
    print('  %-40s %s' % (m.group(1), '存在 ✅' if os.path.exists(p) else '缺失 ❌'))

shutil.rmtree(DEST, ignore_errors=True)
print('\n结论：%s' % ('发布成功且可用 ✅' if not bad and not hits and before == after else '需复查 ❌'))
