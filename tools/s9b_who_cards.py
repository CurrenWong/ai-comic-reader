# -*- coding: utf-8 -*-
"""S9b 人物证卡：每人给「头像 + 有台词的格子 + 页号」，让人一眼认出是谁。

比头部拼图多一个关键信息：他/她在说什么、被怎么称呼。
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
NAMES = os.path.join(ROOT, 'data', 'person_names.json')
OUT = os.path.join(ROOT, 'chars', 'who_cards.jpg')
TOPN = int(sys.argv[1]) if len(sys.argv) > 1 else 6


def trim(im, thr=28, pad=2):
    import numpy as np
    a = np.asarray(im.convert('L'))
    m = a > thr
    if m.sum() < 40:
        return im
    rr = np.where(m.any(axis=1))[0]
    cc = np.where(m.any(axis=0))[0]
    return im.crop((max(0, int(cc[0]) - pad), max(0, int(rr[0]) - pad),
                    min(a.shape[1], int(cc[-1]) + pad), min(a.shape[0], int(rr[-1]) + pad)))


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


def main():
    graph = json.load(open(GRAPH, encoding='utf-8'))
    names = {x['id']: x for x in json.load(open(NAMES, encoding='utf-8'))}
    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]

    # page → row
    by_page = {r['page']: r for r in rows}
    # pid → [(page, panel_id, dialogue, panel_bbox)]
    where = {}
    for r in rows:
        for pn in r['panels']:
            for pid in (pn.get('persons') or []):
                where.setdefault(pid, []).append((r['page'], pn.get('id'),
                                                 pn.get('dialogue') or '', pn.get('bbox')))

    persons = graph['persons'][:TOPN]
    CW, HH, CH = 1000, 150, 210
    H = 12 + len(persons) * (CH + 14)
    sheet = Image.new('RGB', (CW, H), (252, 251, 248))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype('msyh.ttc', 20)
        f2 = ImageFont.truetype('msyh.ttc', 16)
        f3 = ImageFont.truetype('msyh.ttc', 15)
    except Exception:
        f = f2 = f3 = None

    for i, p in enumerate(persons):
        y = 12 + i * (CH + 14)
        pid = p['id']
        # 头像
        hp = os.path.join(ROOT, p['rep'])
        if os.path.exists(hp):
            im = trim(Image.open(hp).convert('RGB'))
            im.thumbnail((HH - 10, CH - 10))
            sheet.paste(im, (14, y + (CH - im.size[1]) // 2))
        # 文字区
        cand = names.get(pid, {}).get('candidates') or []
        hint = '、'.join('%s(%d)' % (c['name'], c['score']) for c in cand[:2]) or '无线索'
        d.text((HH + 6, y + 4), '%s ｜ %d章/%d页 ｜ %s' % (pid, p['n_chapters'], len(p['pages']),
                                                          (p['rep_desc'] or '')[:26]),
               fill=(20, 20, 20), font=f)
        d.text((HH + 6, y + 30), '台词线索：%s' % hint, fill=(150, 80, 55), font=f2)
        g = GUESS.get(pid)
        if g:
            d.text((HH + 6, y + 52), '我的推测：%s' % g, fill=(90, 110, 150), font=f2)
        # 两张带台词的格
        items = sorted([w for w in where.get(pid, []) if w[2]], key=lambda t: -len(t[2]))[:2]
        bx = HH + 6
        for k, (page, panel, dlg, bbox) in enumerate(items):
            row = by_page.get(page)
            if not row or not bbox:
                continue
            full = os.path.join(ROOT, row['file'])
            if not os.path.exists(full):
                continue
            img = Image.open(full).convert('RGB')
            W, Hh = img.size
            x, yy, w, h = bbox
            crop = img.crop((int(x / 1000 * W), int(yy / 1000 * Hh),
                             int((x + w) / 1000 * W), int((yy + h) / 1000 * Hh)))
            crop.thumbnail((150, 120))
            sheet.paste(crop, (bx + k * 160, y + 78))
            d.text((bx + k * 160, y + 202), 'p%d 格%s' % (page, panel), fill=(90, 90, 90), font=f3)
        # 台词正文
        lines = [w[2][:40] for w in items]
        for k, t in enumerate(lines):
            d.text((bx + 330, y + 80 + k * 40), '「%s」' % t, fill=(40, 44, 44), font=f3)
        d.line([(10, y + CH + 6), (CW - 10, y + CH + 6)], fill=(232, 228, 218))

    sheet.save(OUT, quality=92)
    print('->', OUT, sheet.size)


if __name__ == '__main__':
    main()
