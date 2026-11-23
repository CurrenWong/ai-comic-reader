# -*- coding: utf-8 -*-
"""看 chars/gallery 与几个待清理目录的内容构成。"""
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

for d in ['chars/gallery', 'chars/temp/thumbs', 'chars/temp/sheets', 'data/tmp/crops',
          'data/tmp/faces', 'data/tmp/mplcache']:
    if not os.path.isdir(d):
        continue
    ext = Counter()
    tot = 0
    n = 0
    for root, _, fs in os.walk(d):
        for f in fs:
            n += 1
            ext[os.path.splitext(f)[1].lower()] += 1
            try:
                tot += os.path.getsize(os.path.join(root, f))
            except Exception:
                pass
    print('%-22s %5d 文件 %7.1f MB  %s' % (d, n, tot / 1024 / 1024, dict(ext.most_common(6))))

print('\n=== data/tmp 非保留项的体积统计 ===')
KEEP = {'heads_full.jsonl'}
KEEP_PRE = ('emb_clipvitbasepatch32', 'emb_dinov2small', 'emb_siglipbasepatch16224',
            'emb_extra_')
del_files = 0
del_bytes = 0
ext = Counter()
for f in os.listdir('data/tmp'):
    p = os.path.join('data/tmp', f)
    if not os.path.isfile(p):
        continue
    if f in KEEP or f.startswith(KEEP_PRE):
        continue
    del_files += 1
    del_bytes += os.path.getsize(p)
    ext[os.path.splitext(f)[1].lower()] += 1
print('  待删文件 %d 个，%.1f MB' % (del_files, del_bytes / 1024 / 1024))
print('  类型：%s' % dict(ext.most_common(10)))

print('\n=== tools/util 里的脚本（按名字前缀归类）===')
util = sorted(f for f in os.listdir('tools/util') if f.endswith('.py'))
cur = ['make_truth_final.py', 'render_truth_final.py', 'render_truth_md.py',
       'verify_siglip.py', 'embed_extra.py', 'four_people_img.py', 'emb_report.py']
print('  保留（当前在用）：%s' % '、'.join(cur))
print('  其余 %d 个：' % (len(util) - len(cur)))
print('  ' + '、'.join(util)[:1500])
