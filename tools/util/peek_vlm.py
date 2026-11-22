# -*- coding: utf-8 -*-
"""看 pages.vlm.jsonl 里 panel 是否带人物框（若有，切头可离线完成）。"""
import io
import json

os_path = r'D:\Project\AI_comic_reader\data\pages.vlm.jsonl'
for line in io.open(os_path, encoding='utf-8'):
    r = json.loads(line)
    pns = r.get('vlm', {}).get('panels') or []
    if not pns:
        continue
    pn = pns[0]
    print('file:', r['file'])
    print('panel keys:', list(pn))
    print(json.dumps(pn, ensure_ascii=False)[:700])
    break
