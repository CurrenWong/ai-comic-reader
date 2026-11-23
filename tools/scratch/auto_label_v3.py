# -*- coding: utf-8 -*-
"""用 v3 属性（8 采样）重做归类规则，并与已知人物簇对照验证。"""
import io
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
attrs = json.load(open('data/tmp/cluster_attrs_v3.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
named_files = {f for fs in pf.values() for f in fs}

COLOR = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '青', '粉']
BAND_KW = ('头带', '头巾', '绑带', '发带', '帽', '额带', '白带', '黑带')
EAR_KW = ('尖耳', '兽耳')
BIG_EAR = ('大圆', '圆环', '大耳环')
BLUE_EYE = ('蓝', '绿', '紫')


def stats(cid):
    a = (attrs.get(cid) or {}).get('attrs') or {}
    if not a:
        return None
    vals = list(a.values())
    n = len(vals)

    def col(field):
        cc = Counter()
        for v in vals:
            for t in COLOR:
                if t in (v.get(field) or ''):
                    cc[t] += 1
        if not cc:
            return '', 0.0
        tot = sum(cc.values())
        best = cc.most_common(1)[0]
        if '蓝' in cc and cc['蓝'] / max(1, tot) >= 0.5:
            return '蓝', cc['蓝'] / max(1, tot)
        return best[0], best[1] / max(1, tot)

    def maj(field):
        c = Counter((v.get(field) or '').strip() for v in vals if (v.get(field) or '').strip())
        return c.most_common(1)[0][0] if c else ''

    band = sum(1 for v in vals if any(k in (v.get('wear') or '') for k in BAND_KW)) / n
    ear = sum(1 for v in vals if any(k in (v.get('ears') or '') for k in EAR_KW)) / n
    big = sum(1 for v in vals if any(k in (v.get('acc') or '') for k in BIG_EAR)) / n
    purple = sum(1 for v in vals if '紫' in (v.get('eyes') or '')) / n
    hair_col, hair_agree = col('hair')
    eye_col, eye_agree = col('eyes')
    return {'n': n, 'hair': hair_col, 'hair_agree': round(hair_agree, 2),
            'eyes': eye_col, 'eyes_agree': round(eye_agree, 2),
            'band': round(band, 2), 'ear': round(ear, 2), 'big': round(big, 2),
            'purple': round(purple, 2), 'wear': maj('wear'), 'ears': maj('ears'),
            'acc': maj('acc'), 'summary': maj('summary')}


def judge(st):
    # 玄离：尖耳/兽耳过半，或紫瞳过半
    if st['ear'] >= 0.5 or st['purple'] >= 0.5:
        return '玄离'
    # 老君：蓝发 + 头饰过半（或大圆耳饰过半）
    if st['hair'] == '蓝' and (st['band'] >= 0.5 or st['big'] >= 0.5):
        return '老君'
    # 无限：蓝发 + 基本无头饰 + 蓝系瞳 + 发色一致性 ≥0.6
    if (st['hair'] == '蓝' and st['hair_agree'] >= 0.6 and st['band'] < 0.25
            and st['eyes'] in BLUE_EYE and st['eyes_agree'] >= 0.5):
        return '无限'
    return '其他'


rows = []
for cid, c in clusters.items():
    if c['n'] < 6:
        continue
    st = stats(cid)
    if not st:
        continue
    fs = [f for f in c['files'] if f not in named_files]
    rows.append({'id': cid, 'n': c['n'], 'pages': len(c['pages']),
                 'label': judge(st), 'named': len(fs) < 6,
                 'files': (fs or c['files'])[:8], **st})

print('v3 属性规则：', dict(Counter(r['label'] for r in rows)))

# 对照：已知人物簇是否被正确判
print('\n已知人物簇的自检：')
for person in ('玄离', '清凝', '老君', '无限'):
    ok = bad = 0
    details = []
    for r in rows:
        if not r['named']:
            continue
        # 该簇在当前命名表里属于谁
        cf = set(clusters[r['id']]['files'])
        owner, best_frac = None, 0.0
        for pn, fs in pf.items():
            fs = set(fs)
            if not fs:
                continue
            frac = len(cf & fs) / max(1, len(cf & fs) + len(cf - fs))
            if frac > best_frac:
                owner, best_frac = pn, frac
        if not owner:
            continue
        if owner == person and r['label'] == owner:
            ok += 1
        else:
            bad += 1
            details.append('%s→%s(带%.0f 耳%.0f 紫%.0f)'
                           % (r['id'], r['label'], r['band'] * 100, r['ear'] * 100,
                              r['purple'] * 100))
    print('  %-4s 一致 %d，不一致 %d  %s' % (person, ok, bad, ' '.join(details[:6])))

json.dump(rows, open('data/tmp/auto_labels_v3.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/auto_labels_v3.json')
