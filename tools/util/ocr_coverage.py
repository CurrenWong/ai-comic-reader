# -*- coding: utf-8 -*-
"""检查 OCR 覆盖：ocr.jsonl 有多少页。"""
import io
import json

os = __import__('os')
os.chdir(r'D:\Project\AI_comic_reader')

pages = set()
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    try:
        pages.add(int(json.loads(line)['page']))
    except Exception:
        pass
print('ocr.jsonl 覆盖 %d 页' % len(pages))

idx = json.load(open('data/index.json', encoding='utf-8'))['entries']
miss = [e['page'] for e in idx if e['page'] not in pages]
print('缺 OCR 的页：%d' % len(miss))
if miss:
    print('  范围：%d–%d，示例 %s' % (min(miss), max(miss), miss[:15]))

vlm = set()
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    vlm.add(json.loads(line)['file'])
print('\n页面结构化覆盖 %d / %d' % (len(vlm), len(idx)))
