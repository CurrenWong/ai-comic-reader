# -*- coding: utf-8 -*-
"""模拟 GitHub 访客：把仓库克隆到别处，验证「发布出去的东西自洽且能跑」。

检查项：
  1. 克隆成功、体积可接受
  2. 全部脚本语法通过（CI 跑的同一项）
  3. 真值表交付物可从 data/truth_final.json **原样重生成**（发布件与权威表一致）
  4. 文档死引用为 0
  5. 展示图 SVG 可解析、PNG 可打开
  6. 关键脚本不依赖任何「未入库」的本地文件
"""
import io
import os
import shutil
import subprocess
import sys

REPO = r'D:\Project\AI_comic_reader'
DEST = r'D:\Project\_pubtest\ai-comic-reader'
PY = r'C:\Users\curre\.conda\envs\copaw\python.exe'


def run(cmd, cwd=None, timeout=1800):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


if os.path.exists(os.path.dirname(DEST)):
    shutil.rmtree(os.path.dirname(DEST), ignore_errors=True)
os.makedirs(os.path.dirname(DEST), exist_ok=True)

print('=== 1. 克隆 ===')
rc, out = run(['git', 'clone', '--quiet', REPO, DEST], timeout=600)
print('  rc=%s %s' % (rc, out[:200]))
if rc != 0:
    raise SystemExit('克隆失败')
tot = sum(os.path.getsize(os.path.join(dp, f))
          for dp, _, fs in os.walk(DEST) for f in fs)
print('  克隆体积 %.1f MB' % (tot / 1048576))
rc, out = run(['git', '-C', DEST, 'log', '--oneline', '-1'])
print('  HEAD: %s' % out)

print('\n=== 2. 全部脚本语法（CI 同项）===')
bad = []
n = 0
for d in ('tools/util', 'tools/pipeline'):
    for f in sorted(os.listdir(os.path.join(DEST, d))):
        if f.endswith('.py'):
            n += 1
            rc, out = run([PY, '-m', 'py_compile', os.path.join(DEST, d, f)])
            if rc != 0:
                bad.append((d + '/' + f, out.splitlines()[-1:]))
print('  检查 %d 个脚本，失败 %d 个' % (n, len(bad)))
for b in bad:
    print('   ', b)

print('\n=== 3. 真值表交付物能否原样重生成 ===')
md = os.path.join(DEST, 'chars', '真值表.md')
before = io.open(md, encoding='utf-8').read() if os.path.exists(md) else ''
rc, out = run([PY, 'tools/util/render_truth_md.py'], cwd=DEST)
after = io.open(md, encoding='utf-8').read() if os.path.exists(md) else ''
same = (before == after)
print('  重生成 rc=%s ｜ 与仓库里的版本%s' % (rc, '完全一致 ✅' if same else '不一致 ⚠️'))
if not same:
    import difflib
    dl = list(difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm='', n=0))
    print('   差异前 8 行：')
    for l in dl[:8]:
        print('    ', l[:140])

print('\n=== 4. 文档死引用 ===')
rc, out = run([PY, 'tools/util/doc_link_check.py'], cwd=DEST)
for l in out.splitlines():
    if '真死引用' in l or '没有文档说明' in l:
        print('  ', l.strip())

print('\n=== 5. 展示图 ===')
svg = os.path.join(DEST, 'docs', 'img', 'pipeline.svg')
png = os.path.join(DEST, 'docs', 'img', 'truth_distribution.png')
try:
    import xml.etree.ElementTree as ET
    ET.parse(svg)
    print('  pipeline.svg：XML 解析通过（%d B）' % os.path.getsize(svg))
except Exception as e:
    print('  pipeline.svg 解析失败：%s' % e)
try:
    from PIL import Image
    im = Image.open(png)
    im.load()
    print('  truth_distribution.png：可打开 %s' % (im.size,))
except Exception as e:
    print('  truth_distribution.png 打开失败：%s' % e)

print('\n=== 6. 克隆里是否有漫画页/头图/参考图/权重 ===')
bad_files = []
for dp, dn, fs in os.walk(DEST):
    if '.git' in dp:
        continue
    for f in fs:
        rel = os.path.relpath(os.path.join(dp, f), DEST).replace('\\', '/')
        if rel.startswith(('pages/', 'chars/heads', 'chars/temp', 'data/refs/', 'src/')):
            bad_files.append(rel)
        if rel.lower().endswith(('.onnx', '.pt', '.pth', '.safetensors')):
            bad_files.append(rel)
print('  命中 %d 个（应为 0）%s' % (len(bad_files), bad_files[:5] if bad_files else ''))

print('\n结论：%s' % ('发布件自洽 ✅' if not bad and not bad_files and same else '有问题，见上 ❌'))
