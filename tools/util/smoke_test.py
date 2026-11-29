# -*- coding: utf-8 -*-
"""整理后的冒烟测试：在用的每条路径都真跑一遍（只读或重渲染，不改数据）。"""
import io
import json
import os
import py_compile
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
PY = sys.executable
ok, bad = [], []


def run(cmd, tag, timeout=900):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=timeout)
    tail = ((r.stdout or '') + (r.stderr or '')).strip().splitlines()[-2:]
    (ok if r.returncode == 0 else bad).append(tag)
    print('  %-22s rc=%s  %s' % (tag, r.returncode, ' | '.join(tail)[:150]))


print('=== 语法检查：tools/util 与 tools/pipeline 全部脚本 ===')
n = 0
for d in ['tools/util', 'tools/pipeline']:
    for f in sorted(os.listdir(d)):
        if f.endswith('.py'):
            n += 1
            try:
                py_compile.compile(os.path.join(d, f), doraise=True)
            except Exception as e:
                bad.append('%s/%s 语法' % (d, f))
                print('  FAIL %s/%s -> %s' % (d, f, e))
print('  共检查 %d 个脚本，失败 %d 个' % (n, len([x for x in bad])))

print('\n=== 真值表链路 ===')
run([PY, 'tools/util/render_truth_md.py'], 'render_truth_md')
run([PY, 'tools/util/render_truth_final.py'], 'render_truth_final')
run([PY, 'tools/util/final_checkup.py'], 'final_checkup')

print('\n=== 数据与交付图落地检查 ===')
for p in ['chars/真值表.md', 'chars/真值表.png', 'chars/真值表验证.png',
          'chars/temp/heads_v4', 'data/truth_final.json', 'data/characters.json',
          'data/tmp/emb_siglipbasepatch16224.npy', 'data/tmp/panel_emb_siglip.npy',
          'docs/REPO.md', 'docs/CLEANUP.md', 'docs/FINDINGS.md']:
    e = os.path.exists(p)
    (ok if e else bad).append(p)
    print('  %-46s %s' % (p, '✅' if e else '❌ 缺失'))

print('\n=== 新角色工具链（--help / 只读路径）===')
run([PY, 'tools/util/add_character.py', '--help'], 'add_character --help')
# 注意：ref_search.py 是「名字+参考图写死在脚本里、一跑就执行」的一次性工具，
# 无参调用 = 真跑一遍并回写 data/char_ext/<名>_ref.json（含 VLM 结果，非只打用法）
# → 不放进冒烟，避免每次冒烟都改写数据文件。
run([PY, 'tools/util/panel_match.py'], 'panel_match 无参（只编码画格，写 data/tmp/panel_emb_siglip.*）')

print('\n=== 真值表内容复核 ===')
t = json.load(io.open('data/truth_final.json', encoding='utf-8'))
tot = sum(v['n'] for v in t['person'].values())
print('  total=%s  Σn=%d  角色=%s' % (t['total'], tot, list(t['person'])))
print('  一致：%s' % ('✅' if t['total'] == tot else '❌'))

print('\n=== _trash 未入库检查 ===')
r = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
touch = [x for x in r.stdout.splitlines() if '_trash' in x]
print('  _trash 出现在 git 状态里的行数：%d（应为 0）' % len(touch))

print('\n===== 结论：通过 %d 项，失败 %d 项 =====' % (len(ok), len(bad)))
for b in bad:
    print('  ✗ %s' % b)
