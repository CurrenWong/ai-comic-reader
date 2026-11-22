# -*- coding: utf-8 -*-
"""打印某页喂给汇总模型的"事实行"，用于检查姓名是否进入上下文。"""
import json
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

pages = {int(x) for x in sys.argv[1].split(',')}
rows = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'panels.jsonl'), encoding='utf-8')]
for r in rows:
    if r['page'] not in pages:
        continue
    for pn in r['panels']:
        print('p%-4d 格%-3s 人物名=%-10s 台词=%s' % (
            r['page'], pn.get('id'), '/'.join(pn.get('char_names') or []) or '-',
            (pn.get('dialogue') or '')[:30]))
