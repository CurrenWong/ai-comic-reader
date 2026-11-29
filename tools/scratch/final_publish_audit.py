# -*- coding: utf-8 -*-
"""发布前最终体检：将被公开的文件清单、体积、是否含图片/版权素材、README 自洽性。"""
import io
import os
import re
import subprocess
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)


def git(*a):
    return subprocess.run(['git'] + list(a), stdout=subprocess.PIPE).stdout


raw = git('ls-files', '-z')
files = [f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f]
print('=== 将被公开的文件 ===')
print('总数: %d ｜ 分支: %s ｜ 提交数: %s'
      % (len(files),
         subprocess.run(['git', 'branch', '--show-current'], capture_output=True,
                        text=True).stdout.strip(),
         subprocess.run(['git', 'rev-list', '--count', 'HEAD'], capture_output=True,
                        text=True).stdout.strip()))

sizes = Counter()
total = 0
imgs = []
for f in files:
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if os.path.exists(p):
        s = os.path.getsize(p)
        total += s
        top = f.split('/')[0] if '/' in f else '(根)'
        sizes[top] += s
        if re.search(r'\.(png|jpe?g|gif|webp|bmp)$', f, re.I):
            imgs.append((s, f))
print('合计 %.1f MB' % (total / 1048576))
for k, v in sizes.most_common():
    print('   %7.2f MB  %s' % (v / 1048576, k))

print('\n=== 会被公开的图片（应只有自绘图表）===')
for s, f in sorted(imgs, reverse=True):
    print('   %8.1f KB  %s' % (s / 1024, f))
if not imgs:
    print('   （无）')

print('\n=== 检查：是否有漫画页/头图/参考图混入 ===')
bad = [f for f in files if re.search(r'(^pages/|^chars/(heads|temp|heads_v4|gallery)/'
                                     r'^data/refs/|^src/)', f)]
print('   命中 %d 个（应为 0）' % len(bad))
for b in bad[:10]:
    print('     ', b)

print('\n=== 检查：.onnx/.pt/.pth 等模型权重是否混入 ===')
w = [f for f in files if re.search(r'\.(onnx|pt|pth|ckpt|safetensors|bin)$', f, re.I)]
print('   命中 %d 个（应为 0）' % len(w))
for x in w[:10]:
    print('     ', x)

print('\n=== 检查：跟踪文件里有没有密钥 ===')
PAT = re.compile(r'(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{16,}|DASHSCOPE_API_KEY\s*=\s*["\'][^"\']{8,})')
hits = []
for f in files:
    p = os.path.join(ROOT, f.replace('/', os.sep))
    if not os.path.exists(p) or os.path.getsize(p) > 3 * 1048576:
        continue
    if not re.search(r'\.(py|md|json|jsonl|txt|yml|yaml|cfg|toml|env|sh|bat|ps1|svg)$', f, re.I):
        continue
    t = io.open(p, encoding='utf-8', errors='replace').read()
    for m in PAT.finditer(t):
        hits.append((f, t[:m.start()].count('\n') + 1))
print('   命中 %d 处（应为 0）' % len(hits))
for h in hits[:8]:
    print('     ', h)

print('\n=== README 自洽性 ===')
rd = io.open('README.md', encoding='utf-8').read()
links = re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', rd)
miss = [l for l in links if not l.startswith('http') and not os.path.exists(l.split('#')[0])]
print('   README 链接 %d 个，死链 %d 个' % (len(links), len(miss)))
for m in miss:
    print('     ', m)
print('   README 提到 245/193 等数字:', [w for w in ['193', '233', '245'] if w in rd])
