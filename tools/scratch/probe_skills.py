# -*- coding: utf-8 -*-
"""探查 skills 目录布局与现有 SKILL.md 的 frontmatter 格式。"""
import glob
import io
import os

WS = r'%WORKSPACE%\skills'
print('workspace skills:', sorted(os.listdir(WS)))
for f in sorted(glob.glob(os.path.join(WS, '*', 'SKILL.md')))[:3]:
    t = io.open(f, encoding='utf-8').read().splitlines()
    print('\n--- %s ---' % f)
    print('\n'.join(t[:12]))
proj = r'%REPO%'
print('\n项目根目录里有 skills 目录吗:', os.path.isdir(os.path.join(proj, 'skills')))
