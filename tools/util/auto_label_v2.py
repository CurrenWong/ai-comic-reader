# -*- coding: utf-8 -*-
"""用结构化属性重做自动归类，并与旧版（描述关键词规则）对比。"""
import io
import json
import os
import re
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

clusters = json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))
attrs = json.load(open('data/tmp/cluster_attrs_v2.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
named_files = {f for fs in pf.values() for f in fs}

COLOR = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '青', '粉']
BAND_KW = ('头带', '头巾', '绑带', '发带', '帽', '额带', '白带', '黑带')
EAR_KW = ('尖耳', '兽耳')
BIG_EAR = ('大圆', '圆环', '大耳环')


def tokens(text, pool):
    return [c for c in pool if c in (text or '')]


def stats(cid):
    """从属性表聚合簇级特征。"""
    a = (attrs.get(cid) or {}).get('attrs') or {}
    if not a:
        return None
    vals = list(a.values())
    n = len(vals)

    def maj(field):
        c = Counter((v.get(field) or '').strip() for v in vals if (v.get(field) or '').strip())
        return c.most_common(1)[0][0] if c else ''

    hairs = []
    for v in vals:
        hairs += tokens(v.get('hair'), COLOR)
    hair_col = Counter(hairs).most_common(1)[0][0] if hairs else ''
    if '蓝' in hairs:            # 「蓝灰」「深蓝」都算蓝发
        hair_col = '蓝'

    eyes = []
    for v in vals:
        eyes += tokens(v.get('eyes'), COLOR)
    eye_col = Counter(eyes).most_common(1)[0][0] if eyes else ''

    band = sum(1 for v in vals if any(k in (v.get('wear') or '') for k in BAND_KW)) / n
    ear = sum(1 for v in vals if any(k in (v.get('ears') or '') for k in EAR_KW)) / n
    big = sum(1 for v in vals if any(k in (v.get('acc') or '') for k in BIG_EAR)) / n
    return {'n': n, 'hair': hair_col, 'eyes': eye_col, 'band': round(band, 2),
            'ear': round(ear, 2), 'big': round(big, 2),
            'wear': maj('wear'), 'ears': maj('ears'), 'acc': maj('acc'),
            'summary': maj('summary')}


rows = []
for c in clusters:
    if c['n'] < 6:
        continue
    fs = [f for f in c['files'] if f not in named_files]
    st = stats(c['id'])
    if not st:
        continue
    is_named = len(fs) < 6      # 已归入某人物的簇（仅验证规则用）
    is_blue = st['hair'] in ('蓝', '青')
    if st['ear'] >= 0.4:
        label = '玄离'
    elif st['band'] >= 0.4 or st['big'] >= 0.4:
        label = '老君'
    elif is_blue and st['band'] < 0.25 and st['eyes'] in ('蓝', '蓝绿', '绿', '浅蓝', '紫'):
        label = '无限'
    else:
        label = '其他'
    rows.append({'id': c['id'], 'n': max(len(fs), 6), 'pages': len(c['pages']),
                 'label': label, 'files': (fs or c['files'])[:8],
                 'named': is_named, **st})

print('属性规则结果：', dict(Counter(r['label'] for r in rows)))

old = {r['id']: r for r in json.load(open('data/tmp/auto_labels.json', encoding='utf-8'))}
chg = []
for r in rows:
    o = old.get(r['id'])
    if o and o['label'] != r['label'] and o['label'] in ('无限', '老君', '玄离'):
        chg.append((r['id'], o['label'], r['label'], r))
print('\n与旧规则不一致的簇：%d' % len(chg))
for cid, a, b, r in chg:
    print('  %-6s %s → %-4s  发%s 瞳%s 带%.0f%% 耳%.0f%%  %s'
          % (cid, a, b, r['hair'], r['eyes'], r['band'] * 100, r['ear'] * 100,
             r['summary'][:30]))

json.dump(rows, open('data/tmp/auto_labels_v2.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/auto_labels_v2.json')
