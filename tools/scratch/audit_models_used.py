# -*- coding: utf-8 -*-
"""查清完整方法用到的全部模型 + 全书规模（页数/章数/格数），用于如实写成本。"""
import json
import os
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

print('=== 全书规模 ===')
idx = json.load(open('data/index.json', encoding='utf-8'))
entries = idx['entries']
print('  页数（index.json entries）：%d' % len(entries))
chapters = sorted({e.get('chapter') for e in entries if e.get('chapter')})
print('  章节数：%d' % len(chapters))

print('\n=== 仓库里跟踪的模型文件 ===')
r = subprocess.run(['git', 'ls-files', 'models'], capture_output=True, text=True)
print('  ' + (r.stdout.strip() or '（无）'))
for m in sorted(os.listdir('models')) if os.path.isdir('models') else []:
    p = os.path.join('models', m)
    print('   %10.1f KB  models/%s%s' % (os.path.getsize(p) / 1024, m,
                                        '/' if os.path.isdir(p) else ''))

print('\n=== 主线里"要调模型"的步骤（从 PIPELINE.md 抠成本列）===')
md = open('docs/PIPELINE.md', encoding='utf-8').read()
i = md.find('| 步骤 | 产物 | 成本 |')
print(md[i:i + 1500])

print('\n=== 解读侧 B~F 的实际调用（stat.json）===')
st = json.load(open('data/tmp/interp5c/stat.json', encoding='utf-8'))
for k in ['calls', 'seconds', 'B_lines', 'B_bubbles', 'C_people', 'C_lines',
          'D2_opt_matched', 'D2_opt_with_identity', 'F_conflicts']:
    print('   %-22s %s' % (k, st.get(k)))
print('   scorer                %s' % st.get('scorer'))

print('\n=== 视觉/文本模型客户端配置 ===')
v = open('tools/pipeline/vlm.py', encoding='utf-8').read()
for line in v.splitlines():
    if any(k in line for k in ['MODEL', 'model=', 'qwen', 'dashscope', 'base_url']):
        print('   ' + line.strip()[:110])
