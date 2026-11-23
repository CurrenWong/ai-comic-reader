# -*- coding: utf-8 -*-
"""收紧规则：发色需过半一致；老君需蓝发+带≥0.5；无限需蓝发+无带+蓝系瞳且一致。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\auto_label_v3.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("""        if not cc:
            return ''
        if '蓝' in cc:
            return '蓝'
        return cc.most_common(1)[0][0]""",
              """        if not cc:
            return '', 0.0
        tot = sum(cc.values())
        best = cc.most_common(1)[0]
        if '蓝' in cc and cc['蓝'] / max(1, tot) >= 0.5:
            return '蓝', cc['蓝'] / max(1, tot)
        return best[0], best[1] / max(1, tot)""")

s = s.replace("""    hair_col = col('hair')
""", "")
s = s.replace("""    return {'n': n, 'hair': col('hair'), 'eyes': col('eyes'),""",
              """    hair_col, hair_agree = col('hair')
    eye_col, eye_agree = col('eyes')
    return {'n': n, 'hair': hair_col, 'hair_agree': round(hair_agree, 2),
            'eyes': eye_col, 'eyes_agree': round(eye_agree, 2),""")

s = s.replace("""def judge(st):
    if st['ear'] >= 0.25 or st['purple'] >= 0.5:
        return '玄离'
    if st['band'] >= 0.4 or st['big'] >= 0.4:
        return '老君'
    if st['hair'] == '蓝' and st['band'] < 0.25 and st['eyes'] in BLUE_EYE:
        return '无限'
    return '其他'""",
              """def judge(st):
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
    return '其他'""")

io.open(P, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('规则已收紧')
