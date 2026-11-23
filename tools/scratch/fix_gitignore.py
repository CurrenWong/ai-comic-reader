# -*- coding: utf-8 -*-
"""修 .gitignore：忽略 _trash/；并把真值表.png 强制入库（*.png 全局忽略了它）。"""
import io
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')


def sh(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


gi = io.open('.gitignore', encoding='utf-8').read()
if '_trash/' not in gi:
    gi = gi.rstrip() + '\n\n# 清理回收站（确认无误后手动删）\n_trash/\n'
    io.open('.gitignore', 'w', encoding='utf-8').write(gi)
    print('.gitignore 已加 _trash/')

if '!chars/真值表.png' not in gi:
    gi = io.open('.gitignore', encoding='utf-8').read()
    gi = gi.rstrip() + '\n# 真值表配图是交付物，强制入库\n!chars/真值表.png\n!data/refs/*.jpg\n'
    io.open('.gitignore', 'w', encoding='utf-8').write(gi)
    print('.gitignore 已加真值表/参考图例外')

for cmd in (['git', 'rm', '-r', '--cached', '-q', '_trash'],
            ['git', 'add', '-f', 'chars/真值表.png'],
            ['git', 'add', '-f', 'data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
             'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg',
             'data/refs/wuxian_upload.png']):
    rc, out = sh(*cmd)
    print('%s → rc=%d %s' % (' '.join(cmd[:3]), rc, out.strip()[:120]))

rc, out = sh('git', 'status', '--short')
print('\nstatus：')
print(out.strip()[:1500] or '（空）')
