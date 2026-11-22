# -*- coding: utf-8 -*-
"""另一个思路的数据盘点：pages.vlm 里的「人物外观文本」有多少、能不能直接拿来聚类。"""
import collections
import io
import os
import json

os.chdir(r'D:\Project\AI_comic_reader')

n_panel = 0
n_char = 0
names = collections.Counter()
lens = []
samples = []
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r.get('vlm', {}).get('panels', []) or []:
        n_panel += 1
        for c in pn.get('chars') or []:
            n_char += 1
            names[c.get('name')] += 1
            ap = c.get('appearance') or ''
            lens.append(len(ap))
            if len(samples) < 6 and len(ap) > 15:
                samples.append(ap)

print('格 %d，人物出现 %d 次，人均 %.1f 字' % (n_panel, n_char, sum(lens) / max(1, len(lens))))
print('名字种类 %d，前 8：%s' % (len(names), names.most_common(8)))
print('\n外观文本样例：')
for s in samples:
    print('  -', s)
