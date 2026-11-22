# -*- coding: utf-8 -*-
"""给 who_cards 加「我的推测」一列，标明是推测而非结论。"""
import io

p = 'tools/s9b_who_cards.py'
s = io.open(p, encoding='utf-8').read()

add = '''
# 我的推测（仅供人工确认，不是结论）
GUESS = {
    'Q01': '医馆/长辈语境（"跟老先生们好好学习"），蓝发+大圆耳饰 → 疑似医馆一方的人',
    'Q02': '反复问师父（虚灵草、人间）→ 像是刚入门的学徒',
    'Q03': '群像士兵/镇民，不是单个人，建议拆掉',
    'Q04': '对话玩笑口吻（"你这小坏蛋"）→ 与主角关系亲近的人',
    'Q05': '"以后我就跟着你混吧"→ 被救下、决定跟随的人',
    'Q06': '"要见师父，当然要成为名正言顺的弟子"→ 最像清凝',
    'Q07': '证件照式正面，缺少语境，待补',
    'Q08': '惊讶表情多、像小孩，待补',
}
'''
s = s.replace('def main():', add.strip() + '\n\n\ndef main():')

s = s.replace(
    "        d.text((HH + 6, y + 30), '台词线索：%s' % hint, fill=(150, 80, 55), font=f2)",
    "        d.text((HH + 6, y + 30), '台词线索：%s' % hint, fill=(150, 80, 55), font=f2)\n"
    "        g = GUESS.get(pid)\n"
    "        if g:\n"
    "            d.text((HH + 6, y + 52), '我的推测：%s' % g, fill=(90, 110, 150), font=f2)")

s = s.replace("            sheet.paste(crop, (bx + k * 160, y + 56))",
              "            sheet.paste(crop, (bx + k * 160, y + 78))")
s = s.replace("            d.text((bx + k * 160, y + 180), 'p%d 格%s' % (page, panel), fill=(90, 90, 90), font=f3)",
              "            d.text((bx + k * 160, y + 202), 'p%d 格%s' % (page, panel), fill=(90, 90, 90), font=f3)")
s = s.replace("            d.text((bx + 330, y + 58 + k * 40), '「%s」' % t, fill=(40, 44, 44), font=f3)",
              "            d.text((bx + 330, y + 80 + k * 40), '「%s」' % t, fill=(40, 44, 44), font=f3)")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
