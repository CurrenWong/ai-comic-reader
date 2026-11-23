# -*- coding: utf-8 -*-
"""修复批量渲染造成的覆盖：恢复图表版 PNG，md 渲染结果改名到 _report.png。

- chars/真值表.png、chars/头图分族统计.png、chars/真值表验证.png、簇相似度矩阵.png
  是「图表版」（deliverable），批量渲染时被同名 md 渲染覆盖/删除 → 从 git 恢复
- md 渲染的版本改名为 <名>_report.png，不再抢同名
"""
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


# 1) 把 md 渲染出来的两个同名文件改名，别占着图表的位置
for base in ['chars/真值表', 'chars/头图分族统计']:
    src, dst = base + '.png', base + '_report.png'
    if os.path.exists(src):
        if os.path.exists(dst):
            os.remove(dst)
        os.rename(src, dst)
        print('改名 %s → %s' % (src, dst))

# 2) 从 git 恢复被覆盖/删除的图表版
rc, out = sh('git', 'checkout', '--', 'chars/真值表.png', 'chars/头图分族统计.png',
             'chars/真值表验证.png', 'chars/头图聚类/簇相似度矩阵.png')
print('恢复图表版 PNG：rc=%d %s' % (rc, out.strip()[:200]))

for f in ['chars/真值表.png', 'chars/头图分族统计.png', 'chars/真值表验证.png',
          'chars/头图聚类/簇相似度矩阵.png', 'chars/真值表_report.png',
          'chars/头图分族统计_report.png']:
    if os.path.exists(f):
        from PIL import Image
        print('  %-42s %s  %.0f KB' % (f, Image.open(f).size,
                                       os.path.getsize(f) / 1024))
