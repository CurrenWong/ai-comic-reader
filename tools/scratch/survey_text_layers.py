# -*- coding: utf-8 -*-
"""盘点仓库里的"可读文本层"：OCR / VLM 页面描述 / 章节 / 人物表等。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')


def sz(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p)
               for f in fs)


print('=== data/ 顶层 ===')
for f in sorted(os.listdir('data')):
    p = os.path.join('data', f)
    kind = 'DIR ' if os.path.isdir(p) else 'FILE'
    print('  %s %-28s %8.2f MB' % (kind, f, sz(p) / 1024 / 1024))

print('\n=== 可能是文本层的东西 ===')
for cand in ['data/ocr', 'data/pages.vlm', 'data/panels.jsonl', 'data/heads.jsonl',
             'data/index.json', 'data/casts2.json', 'data/person_names.json',
             'data/named_pages.json', 'data/named_heads.json']:
    if os.path.exists(cand):
        print('  %-28s %8.2f MB' % (cand, sz(cand) / 1024 / 1024))

# 找所有含中文文本的 json/jsonl 顶层文件
print('\n=== data/ 下 json/jsonl 文件的规模与前 1 条键 ===')
for f in sorted(os.listdir('data')):
    p = os.path.join('data', f)
    if not os.path.isfile(p) or not f.endswith(('.json', '.jsonl')):
        continue
    try:
        if f.endswith('.jsonl'):
            line = io.open(p, encoding='utf-8').readline()
            o = json.loads(line) if line.strip() else None
            print('  %-30s jsonl 首条 keys=%s' % (f, list(o)[:12] if o else None))
        else:
            o = json.load(io.open(p, encoding='utf-8'))
            if isinstance(o, dict):
                print('  %-30s dict keys=%s' % (f, list(o)[:12]))
            elif isinstance(o, list):
                print('  %-30s list len=%d 首项=%s'
                      % (f, len(o), str(o[0])[:100] if o else ''))
    except Exception as e:
        print('  %-30s 读取失败 %s' % (f, e.__class__.__name__))
