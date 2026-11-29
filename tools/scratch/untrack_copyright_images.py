# -*- coding: utf-8 -*-
"""发布前：把含原书素材的图片从版本控制摘出（本地保留），并更新 .gitignore。

被摘出的：
  chars/真值表.png, chars/真值表_附录.png  —— 表格里嵌了原书角色裁切图
  data/refs/*.jpg                          —— 用户上传的参考图（含原书画面）
新增入库：
  docs/img/*.png / *.svg                   —— 自绘管线图与纯数据图表（无版权素材）
"""
import io
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)


def git(*a):
    return subprocess.run(['git'] + list(a), capture_output=True, text=True,
                          encoding='utf-8', errors='replace')


targets = []
for f in ['chars/真值表.png', 'chars/真值表_附录.png']:
    if os.path.exists(f):
        targets.append(f)
for f in sorted(os.listdir('data/refs')) if os.path.isdir('data/refs') else []:
    if f.lower().endswith(('.jpg', '.jpeg', '.png')):
        targets.append('data/refs/' + f)
print('准备摘出（文件保留在本地，只是不再入库）：')
for t in targets:
    r = git('rm', '--cached', '--quiet', t)
    print('  %-32s rc=%s' % (t, r.returncode))

p = '.gitignore'
s = io.open(p, encoding='utf-8').read()
old = """# 真值表配图是交付物，强制入库
!chars/真值表.png
!data/refs/*.jpg"""
new = """# 真值表配图含原书角色裁切图 → 公开仓库不入库（本地保留，需要时手动加）
# chars/真值表.png / chars/真值表_附录.png / data/refs/*.jpg

# 自绘的管线图与纯数据图表（无版权素材）→ 入库
!docs/img/*.png
!docs/img/*.svg"""
if old in s:
    s = s.replace(old, new)
    io.open(p, 'w', encoding='utf-8').write(s)
    print('\n.gitignore 已更新')
else:
    print('\n.gitignore 未匹配到待改片段，请手动确认')
