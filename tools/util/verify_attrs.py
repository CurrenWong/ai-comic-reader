# -*- coding: utf-8 -*-
"""验证 v2 属性是否更准：用已知簇的特征反查（老君应有头带、玄离应有尖耳）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

v1 = json.load(open('data/tmp/cluster_attrs.json', encoding='utf-8'))
v2 = json.load(open('data/tmp/cluster_attrs_v2.json', encoding='utf-8'))

CHECK = {
    'K019': ('老君', '应有 头饰/绑带'),
    'K035': ('老君', '应有 头饰/绑带'),
    'K047': ('老君', '应有 头饰/绑带'),
    'K042': ('玄离', '应有 尖耳'),
    'K046': ('玄离', '应有 尖耳'),
    'K008': ('玄离', '应有 尖耳'),
    'K018': ('无限', '应无 头饰(除非受伤)'),
    'K028': ('无限', '应无 头饰'),
    'K003': ('清凝', '黑发双马尾'),
    'K005': ('老君?', '蓝发'),
}


def show(cid):
    a = v1.get(cid, {}).get('attrs', {})
    b = v2.get(cid, {}).get('attrs', {})
    print('\n%s' % cid)
    for k in sorted(set(a) | set(b)):
        x = (a.get(k) or {}).get('summary', '')
        y = (b.get(k) or {}).get('summary', '')
        print('   %d  v1: %-34s v2: %s' % (k, x[:34], y[:34]))


for cid, (who, note) in CHECK.items():
    print('=' * 60)
    print('%s（%s，%s）' % (cid, who, note))
    show(cid)
