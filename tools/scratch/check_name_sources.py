# -*- coding: utf-8 -*-
"""核对：各"名字位置"文件里明王（含别名）到底出现在哪些页/画格。"""
import glob
import io
import json

for p in ['data/tmp/name_locations.json', 'data/tmp/name_locations_ocr.json',
          'data/named_persons.json', 'data/person_names.json',
          'data/user_names.json']:
    try:
        j = json.load(io.open(p, encoding='utf-8'))
    except Exception as e:
        print(p, '读失败', e)
        continue
    print('==== %s  （顶层 %d 项）' % (p, len(j) if hasattr(j, '__len__') else 0))
    if isinstance(j, dict):
        ks = [k for k in j if '明' in k]
        for k in ks:
            v = j[k]
            if isinstance(v, dict):
                print('  %s: pages=%s' % (k, sorted(v.get('pages', []))))
                if v.get('panels'):
                    print('     panels=%s' % v['panels'][:20])
            else:
                print('  %s: %s' % (k, str(v)[:200]))
