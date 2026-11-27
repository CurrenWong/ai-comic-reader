# -*- coding: utf-8 -*-
"""① 旧 zip 真正归位（data/tmp 未纳入 git，故用普通移动）② 给正式脚本加 --pages/--outdir。"""
import io
import os
import shutil

os.chdir(r'D:\Project\AI_comic_reader')
D = 'data/tmp/interp5c'
MOVE = [(f, '_stale_preA') for f in ['五页解读_完整重跑.zip', '五页解读框版v2.zip',
                                     '五页解读框版v3.zip', '补切头_抽查_18个.jpg']] + \
       [(f, '_superseded') for f in ['五页解读框版v4.zip', '五页解读框版v5.zip',
                                     '五页解读框版v6.zip']]
for f, sub in MOVE:
    src, dst = os.path.join(D, f), os.path.join(D, sub, f)
    if os.path.exists(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        print('  归位 %-28s -> %s/' % (f, sub))

BLOCK = """
import argparse
_ap = argparse.ArgumentParser(description='%(desc)s')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--pages', default='48,236,718,875,957')
_A = _ap.parse_args()
OUT = _A.outdir
PAGES = [int(x) for x in _A.pages.split(',') if x.strip()]
"""
SPECS = [
    ('tools/interp/run_pages.py', 'B→C→D→E→F 跑指定页并写盘', "OUT = 'data/tmp/interp5c'",
     ['PAGES = [48, 236, 718, 875, 957]']),
    ('tools/interp/render_sheets.py', '渲染双图层框版', "OUT = 'data/tmp/interp5c'",
     ['PAGES = [48, 236, 718, 875, 957]']),
    ('tools/interp/recalc_match.py', '用模板匹配坐标重算 p↔h 匹配', "OUT = 'data/tmp/interp5c'",
     ['PAGES = [48, 236, 718, 875, 957]']),
    ('tools/interp/apply_policy.py', '身份口径（A：只信头框）', "OUT = 'data/tmp/interp5c'", []),
    ('tools/interp/update_stat.py', '按 d_layer 更新 stat.json', "OUT = 'data/tmp/interp5c'",
     ['PAGES = [48, 236, 718, 875, 957]']),
    ('tools/interp/pack.py', '打包当前产物', "D = 'data/tmp/interp5c'", []),
    ('tools/interp/verify_zip.py', '校验 zip 是否为最新', "D = 'data/tmp/interp5c'", []),
]
for path, desc, anchor, drops in SPECS:
    s = io.open(path, encoding='utf-8').read()
    if anchor not in s:
        print('  ⚠ 锚点未找到: %s（%s）' % (path, anchor))
        continue
    new = BLOCK.replace('%(desc)s', desc)
    if path in ('tools/interp/pack.py', 'tools/interp/verify_zip.py'):
        new += 'D = OUT\n'
    s = s.replace(anchor, new, 1)
    for d in drops:
        s = s.replace(d + '\n', '')
    io.open(path, 'w', encoding='utf-8').write(s)
    print('  加参数: %s' % path)
print('完成')
