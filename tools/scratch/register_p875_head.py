# -*- coding: utf-8 -*-
"""把整页补切的新头登记进权威记录（带 bbox_page），并补算嵌入 + 复验。"""
import io
import json
import os
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')
PY = sys.executable
PG, PANEL = 875, '5'
NEW = {'i': 1, 'bbox_page': [33, 780, 176, 133], 'score': 0.29,
       'desc': '大笑侧脸（用户指认=玄离；整页补切，格划分未覆盖该区域）',
       'file': 'chars/temp/heads_v4/0875_5_1.jpg', 'size': [231, 211],
       'src': 'page_bottom_fill'}
rec_key = '%d_%s' % (PG, PANEL)
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
if any(r.get('key') == rec_key for r in rows):
    print('记录已存在：%s' % rec_key)
else:
    rows.append({'key': rec_key, 'page': PG, 'panel': PANEL, 'n_cand': 1,
                 'heads': [NEW], 'rejected': [],
                 'note': 'page_fill(格划分未覆盖，整页补切)', 'chapter': '八六 聚集',
                 'src': 'step06_heads+user_claim', 'heads_src': 'chars/temp/heads_v4'})
    rows.sort(key=lambda r: (int(r['page']), str(r['panel'])))
    with io.open('data/heads_v4.jsonl', 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('已登记 %s → data/heads_v4.jsonl（%d 格）' % (rec_key, len(rows)))

for cmd in (['tools/util/embed_missing.py'], ['tools/util/verify_siglip.py']):
    r = subprocess.run([PY] + cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace')
    out = [x.strip() for x in (r.stdout or '').splitlines() if x.strip()]
    print('\n$ %s  rc=%d' % (cmd[0], r.returncode))
    for x in out[-6:]:
        if 'Warning' not in x and 'it/s' not in x:
            print('   %s' % x)
