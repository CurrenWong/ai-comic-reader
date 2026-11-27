# -*- coding: utf-8 -*-
"""看某页所有头的模板定位结果（含失败的）。用法：python show_head_pages.py 957"""
import io
import json
import os
import sys

os.chdir(r'D:\Project\AI_comic_reader')
PG = int(sys.argv[1] if len(sys.argv) > 1 else 957)
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
for r in rows:
    if r['page'] != PG:
        continue
    for h in r.get('heads') or []:
        print(' %-16s key=%-8s tm=%-6s bbox_page=%-34s prev=%-30s src=%s'
              % (os.path.basename(h.get('file', '')), r['key'], h.get('tm_score'),
                 h.get('bbox_page'), h.get('bbox_page_prev'), h.get('src')))
        if h.get('bbox_page_lowconf'):
            print('      ⚠️ 低置信定位 %s' % h['bbox_page_lowconf'])
