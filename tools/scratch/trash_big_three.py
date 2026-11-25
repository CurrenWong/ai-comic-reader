# -*- coding: utf-8 -*-
"""把 .venv-cv / models / plan 移入 _trash/2026-11-25/。
先做依赖检查：在用的 tools/util、tools/pipeline 是否引用它们。
"""
import glob
import io
import json
import os
import re
import shutil

os.chdir(r'D:\Project\AI_comic_reader')
STAMP = '2026-11-25'
TRASH = os.path.join('_trash', STAMP)
JOB = [('.venv-cv', 'local_env/.venv-cv', '本地虚拟环境（cv2 那套），非仓库内容；'
        '移动后如需恢复，移回原路径即可（venv 里写死了绝对路径）'),
       ('models', 'models', '人头检测器（yunet/yolov8n-face/head_v20s/lbpcascade）。'
        '当前切头走 VLM，无在用脚本引用，仅已归档的 scratch 脚本引用'),
       ('plan', 'plan', '最初的 16 页方案（html+zip+png），历史交付物')]

print('=== 依赖检查（在用脚本 vs 这三样）===')
pat = re.compile(r'(\.venv-cv|models/|head_v20s|yunet|yolov8n|lbpcascade|plan/|plan\.html)')
hits = []
IGNORE = {'tools/util/trash_big_three.py', 'tools/util/doc_link_check.py',
          'tools/util/dehardcode_counts.py', 'tools/util/sync_counts.py'}
for d in ['tools/util', 'tools/pipeline']:
    for f in sorted(glob.glob(d + '/*.py')):
        if f.replace('\\', '/') in IGNORE:
            continue      # 本脚本自身 + 检查脚本的排除名单，不算依赖
        s = io.open(f, encoding='utf-8', errors='replace').read()
        for m in set(pat.findall(s)):
            hits.append((f, m))
print('  在用脚本命中：%s' % (hits or '无（安全）'))
if hits:
    raise SystemExit('有用脚本引用，停止移动')

print('\n=== 开始移动 ===')
moved = []
for src, dst_rel, why in JOB:
    if not os.path.exists(src):
        print('  %-12s 不存在，跳过' % src)
        continue
    dst = os.path.join(TRASH, dst_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        print('  %-12s 目标已存在，跳过' % src)
        continue
    shutil.move(src, dst)
    n = (sum(len(fs) for _, _, fs in os.walk(dst)) if os.path.isdir(dst) else 1)
    size = 0
    for r, _, fs in os.walk(dst):
        for f in fs:
            try:
                size += os.path.getsize(os.path.join(r, f))
            except Exception:
                pass
    print('  moved %-12s → %-28s %.1f MB / %d 文件' % (src, dst, size / 1048576, n))
    moved.append({'src': src, 'dst': dst, 'why': why,
                  'files': n, 'mb': round(size / 1048576, 1)})

# 追加进总清单
p = 'data/tmp/cleanup_manifest.json'
man = json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else []
man += moved
json.dump(man, io.open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已追加进 %s（共 %d 条）' % (p, len(man)))
print('\n=== _trash 现状 ===')
for d in sorted(os.listdir(TRASH)):
    t = 0
    for r, _, fs in os.walk(os.path.join(TRASH, d)):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(r, f))
            except Exception:
                pass
    print('  %-16s %.1f MB' % (d, t / 1048576))
