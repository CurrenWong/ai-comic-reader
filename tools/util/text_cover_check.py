# -*- coding: utf-8 -*-
"""验证：用「外观文本」能否覆盖已知人物（玄离 42 页 / 清凝 67 页）。"""
import io
import json
import os
import re

os.chdir(r'D:\Project\AI_comic_reader')

idx = {e['file']: e['page'] for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

RULES = {
    '玄离': lambda s: ('尖耳' in s) and ('紫' in s),
    '清凝': lambda s: ('双髻' in s or '双马尾' in s or '两个发髻' in s) or
                      ('短发' in s and '圆眼' in s),
    '老君': lambda s: ('蓝' in s and '长' in s and '发' in s),
}

hits = {k: set() for k in RULES}
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pg = idx.get(r['file'])
    for pn in r.get('vlm', {}).get('panels', []) or []:
        for c in pn.get('chars') or []:
            s = (c.get('appearance') or '') + ' ' + (c.get('name') or '')
            for k, f in RULES.items():
                if f(s):
                    hits[k].add(pg)

gold = {'玄离': 42, '清凝': 67, '老君': 68}   # 已知页数（来自 merge_final）
for k, ps in hits.items():
    print('%s：文本规则命中 %3d 页；已知 %3d 页' % (k, len(ps), gold[k]))
print('\n说明：召回率 = 命中页 / 已知页，纯文本、不切图、不调模型。')
