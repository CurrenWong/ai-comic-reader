# -*- coding: utf-8 -*-
"""用户指认入表：0875_4_1 = 清凝（用户说 p7 是清凝）、0875_5_1 = 玄离（用户说 p11 是玄离，整页补切得到）。
按仓库纪律：改完必须跑 render_truth_md + render_truth_final + final_checkup + verify_siglip。
"""
import io
import json
import os
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')
PY = sys.executable
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))

# 头部描述：优先用记录里已有的 desc
desc = {}
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    for h in r['heads']:
        desc[h['file']] = (h.get('desc') or '').strip()

ADD = [('清凝', 'chars/temp/heads_v4/0875_4_1.jpg', 875,
        desc.get('chars/temp/heads_v4/0875_4_1.jpg') or 'p875 格4 头（用户指认）'),
       ('玄离', 'chars/temp/heads_v4/0875_5_1.jpg', 875,
        desc.get('chars/temp/heads_v4/0875_5_1.jpg') or
        '大笑侧脸（用户指认=玄离；整页补切，格划分未覆盖该区域）')]

for char, f, page, d in ADD:
    v = T['person'].setdefault(char, {'n': 0, 'files': [], 'entries': [], 'pages': [],
                                      'page_count': 0})
    if f in v['files']:
        print('  已存在，跳过 %s' % f)
        continue
    if not os.path.exists(f):
        print('  ! 文件不存在 %s' % f)
        continue
    v['files'].append(f)
    v['entries'].append({'file': f, 'page': page, 'desc': d,
                         'source': '用户指认(2026-11-26 解读流程 p875)'})
    print('  + %s ← %s' % (char, f))

# 重算每个角色的派生字段 + 总表口径
for k, v in T['person'].items():
    v['files'] = list(dict.fromkeys(v['files']))
    v['entries'] = [e for e in v['entries'] if e['file'] in v['files']]
    v['n'] = len(v['files'])
    v['pages'] = sorted({e.get('page') for e in v['entries'] if e.get('page') is not None})
    v['page_count'] = len(v['pages'])
T['total'] = sum(v['n'] for v in T['person'].values())
T['note'] = T.get('note', '') + ' ｜ 2026-11-26 用户指认 p875：0875_4_1=清凝、0875_5_1=玄离'
json.dump(T, io.open('data/truth_final.json', 'w', encoding='utf-8'), ensure_ascii=False,
          indent=1)
print('\n新口径：total=%d ｜ %s' % (T['total'], {k: v['n'] for k, v in T['person'].items()}))

for cmd in (['tools/util/render_truth_md.py'], ['tools/util/render_truth_final.py'],
            ['tools/util/final_checkup.py'], ['tools/util/verify_siglip.py']):
    r = subprocess.run([PY] + cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace')
    out = [x for x in (r.stdout or '').splitlines() if x.strip()]
    keep = [x for x in out if ('total' in x or '留一' in x or '召回' in x or 'SigLIP' in x
                               or '一致' in x or 'FAIL' in x or '声明' in x
                               or '残留' in x)]
    print('\n$ %s  rc=%d' % (cmd[0], r.returncode))
    for x in keep[:8]:
        print('   %s' % x.strip())
