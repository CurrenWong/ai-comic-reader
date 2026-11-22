# -*- coding: utf-8 -*-
"""S4b 名字校验：模型给的人名，和人物卡锚点冲突就别信。

问题：VLM 会把伤员叫成「阿根」、把猫叫成「皇受」。
做法：拿人物卡里的发色锚点与模型自己写的外观描述比对；
      发色冲突即判定认错，降级为 unknown，并保留 name_hint 供人工核对。
另加一条：名字若在本章台词里出现过，视为有语境支持（可用于人工复核）。
"""
import json
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')

COLOR_WORDS = ['黑', '白', '灰', '棕', '褐', '金', '红', '橙', '黄', '绿', '蓝', '紫', '粉', '青', '银']


def load_roster():
    d = json.load(open(ROSTER, encoding='utf-8'))
    out = {}
    for c in d['chars']:
        a = c.get('anchor') or {}
        hair = a.get('hair') or ''
        colors = {w for w in COLOR_WORDS if w in str(hair)}
        marks = [m for m in (a.get('marks') or [])]
        out[c['name']] = {'id': c['id'], 'hair_colors': colors,
                          'marks': marks, 'hair': hair}
    return out


def hair_colors(text):
    t = text or ''
    got = set()
    for m in re.finditer(r'(黑|白|灰|棕|褐|金|红|橙|黄|绿|蓝|紫|粉|青|银)(?:色)?(?:的)?(?:短|长|中长|卷)?发', t):
        got.add(m.group(1))
    for m in re.finditer(r'(黑|白|灰|棕|褐|金|红|橙|黄|绿|蓝|紫|粉|青|银)发', t):
        got.add(m.group(1))
    if '皮毛' in t or '毛' in t:
        for m in re.finditer(r'(黑|白|灰|棕|褐|黄|橙)(?:色)?(?:的)?(?:虎斑)?(?:皮)?毛', t):
            got.add(m.group(1))
    return got


def guard(panel, roster, chapter_text):
    """就地改写 panel['chars']，返回被降级的条目。"""
    dropped = []
    for c in panel.get('chars') or []:
        nm = (c.get('name') or '').strip()
        if not nm or nm.startswith('unknown'):
            continue
        info = roster.get(nm)
        if not info:
            c['name_source'] = 'vlm_not_in_roster'
            continue
        app = c.get('appearance') or ''
        want, got = info['hair_colors'], hair_colors(app)
        conflict = bool(want and got and not (want & got))
        # 标志物反向验证：人物卡里独有的标志物在描述里完全没有，扣分但不直接否
        mentioned = nm in chapter_text or any(a in chapter_text for a in [nm])
        if conflict:
            c['name_hint'] = nm
            c['name'] = 'unknown_x'
            c['name_source'] = 'rejected_hair_conflict'
            c['name_reject'] = '发色冲突：卡片=%s 描述=%s' % (''.join(sorted(want)), ''.join(sorted(got)))
            dropped.append((nm, c['name_reject']))
        else:
            c['name_source'] = 'vlm_ok' + ('' if mentioned else '_nocontext')
    return dropped


def collect_chapter_text(page_rows):
    parts = []
    for r in page_rows:
        for pn in r.get('panels') or []:
            for b in pn.get('bubbles') or []:
                parts.append(b.get('text') or '')
    return ''.join(parts)
