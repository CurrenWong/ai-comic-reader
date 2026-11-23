# -*- coding: utf-8 -*-
"""重建真值表种子（v2）：四人各 10 张最可靠头图。

判别规则来自「你确认过的面板」里读出的特征（docs 里也记过）：
  清凝：黑/棕发（齐刘海·双髻·双马尾）＋ 蓝/青绿大眼，无须无角
  老君：深蓝发 ＋ 额带/头带/白带/黑带银饰 ＋ 蓝色大耳环
  无限：深蓝发 ＋ 绷带/布带（或深灰黑发束髻＋红绳），**排除额带**
  玄离：**尖耳** ＋ 蓬松发 ＋ 蓝/紫瞳

硬约束：
  ① 四人之间互斥（同一张图只能归一人）
  ② 同页最多 2 张
  ③ 裁图质量过滤（糊/纯气泡/只剩头顶/背影/过小）
  ④ 优先给「你确认过的格」里的头

输出：data/truth_seeds.json、data/tmp/seeds.jpg
"""
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = ['蓝', '黑', '棕', '褐', '金', '银', '白', '灰', '绿', '红', '紫', '青', '粉']
RE_HAIR = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*[^，。；]{0,4}?(发|头发)')
RE_EYE = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*(瞳|眼|眸)')
BAD_KW = ['模糊', '仅展示', '文字', '气泡', '头发顶部', '背影', '后脑', '无法辨认',
          '不清', '只见', '局部', '被遮挡', '发顶']

HAIR_KW = ['头带', '头巾', '绑带', '发带', '额带', '白带', '黑带', '额饰', '绷带',
           '布带', '耳环', '耳饰', '耳坠', '大圆', '圆环', '红绳', '颈圈', '项链',
           '眼镜', '面罩', '胡须', '络腮胡', '白须', '长须', '尖耳', '兽耳',
           '双髻', '发髻', '马尾', '齐刘海', '刘海', '汗', '白衣', '蓝衣', '黑衣']
EYE_KW = ['紫', '蓝', '绿', '青', '金', '黑', '棕', '红', '灰', '白']


def parse(d):
    p = {'hair': '', 'eyes': '', 'kw': []}
    if not d:
        return p
    m = RE_HAIR.search(d)
    if m:
        p['hair'] = m.group(2)
    m = RE_EYE.search(d)
    if m:
        p['eyes'] = m.group(2)
    p['kw'] = [k for k in HAIR_KW if k in d]
    return p


def has(d, *ks):
    return any(k in d for k in ks)


RULES = {
    '清凝': {
        'hair': {'黑', '棕', '褐'},
        'eye': {'蓝', '绿', '青', '蓝绿', '浅蓝', '蓝绿'},
        'need': [],
        'deny': ['尖耳', '兽耳', '胡须', '络腮胡', '白须', '长须', '绷带', '布带',
                 '额带', '头带', '白带', '黑带'],
        'plus': ['齐刘海', '双髻', '马尾', '大圆眼', '大眼', '刘海', '双马尾'],
    },
    '老君': {
        'hair': {'蓝', '银'},
        'eye': {'蓝', '黑', '紫'},
        'need': [],
        'deny': ['尖耳', '兽耳', '绷带', '布带', '双马尾', '双髻', '红绳', '紫瞳',
                 # 关键修正（用户指认）：白额带/白纹/银饰是「无限」，不是老君
                 '白带', '白纹', '白色头带', '白色发带', '白色布带', '白色额带'],
        'plus': ['黑带', '黑发带', '银饰', '银链', '耳环', '耳饰', '大圆耳环',
                 '额饰', '额带', '头带', '头巾', '蓝瞳', '白衣', '黑发'],
    },
    '无限': {
        'hair': {'蓝', '银', '黑', '灰'},
        'eye': {'蓝', '绿', '青', '黑'},
        'need': [],
        'deny': ['额带黑带', '黑带', '尖耳', '兽耳', '双马尾', '双髻', '齐刘海',
                 '大圆眼', '紫瞳', '胡须', '络腮胡', '卷短发', '卷发'],
        'plus': ['白带', '白纹', '白色头带', '白色发带', '白色布带', '白色额带',
                 '绷带', '布带', '红绳', '汗', '水珠', '水滴', '银珠', '银饰',
                 '银链', '耳环', '耳饰', '大圆耳环', '额饰', '额带'],
    },
    '玄离': {
        'hair': {'蓝', '黑', '灰'},
        'eye': {'蓝', '紫', '黑'},
        'need': ['尖耳', '兽耳'],
        'deny': ['额带', '头带', '白带', '黑带', '双马尾'],
        'plus': ['蓬松', '卷', '红绳', '金环', '耳饰', '额饰', '深蓝', '灰黑'],
    },
}

# 读数据
un = json.load(open('data/user_names.json', encoding='utf-8'))
graph = json.load(open('data/person_graph3.json', encoding='utf-8'))
persons = {p['id']: p for p in graph['persons']}
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

HEAD_DIR = 'chars/temp/heads_v4'
all_files = sorted(HEAD_DIR + '/' + f for f in os.listdir(HEAD_DIR) if f.endswith('.jpg'))

confirmed = defaultdict(set)
for p, v in un.items():
    items = []
    for q in v.get('pids') or []:
        items += persons.get(q, {}).get('members', [])
    items += v.get('extra_members') or []
    for f in items:
        b = os.path.basename(f).lstrip('p').split('_')
        if len(b) >= 2:
            confirmed[p].add((b[0], b[1]))

panel_of = lambda f: (os.path.basename(f)[:-4].split('_')[0],
                       os.path.basename(f)[:-4].split('_')[1])

# 质量过滤 + 规则命中
cands = {}
for f in all_files:
    d = desc_of.get(f, '')
    if not d or any(k in d for k in BAD_KW):
        continue
    try:
        with Image.open(f) as im:
            w, h = im.size
    except Exception:
        continue
    if w < 90 or h < 90:
        continue
    p = parse(d)
    if not p['hair'] and not p['eyes']:
        continue
    cands[f] = p

print('候选头图 %d（质量过滤后）' % len(cands))

# 把规则落盘，供 rebuild_truth_v2.py 复用（硬门禁）
json.dump({p: {'hair': sorted(r['hair']), 'eye': sorted(r['eye']),
                'need': r['need'], 'deny': r['deny'], 'plus': r['plus']}
           for p, r in RULES.items()},
          open('data/tmp/seed_rules.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)


def match(person, f):
    """返回 (得分, 理由)；不符合硬规则返回 None。"""
    r = RULES[person]
    d = desc_of.get(f, '')
    p = cands[f]
    if p['hair'] and p['hair'] not in r['hair']:
        return None
    if p['eyes'] and p['eyes'] not in r['eye']:
        return None
    for k in r['deny']:
        if k in d:
            return None
    for k in r['need']:
        pass
    if r['need'] and not any(k in d for k in r['need']):
        return None
    s = 0.0
    reasons = []
    for k in r['plus']:
        if k in d:
            s += 1.0
            reasons.append(k)
    confirmed_hit = panel_of(f) in confirmed.get(person, set())
    if confirmed_hit:
        s += 3.0
        reasons.append('确认格')
    if s == 0:
        return None          # 没有任何判别特征 → 不可靠
    return s, reasons


# 按「确认证据强度」排序处理，保证互斥时人证优先
order = ['清凝', '老君', '玄离', '无限']
taken = set()
seeds = {}
for person in order:
    scored = []
    for f in cands:
        m = match(person, f)
        if m:
            scored.append((f, m[0], m[1]))
    scored.sort(key=lambda x: -x[1])
    picked, per_page = [], Counter()
    for f, s, why in scored:
        if f in taken:
            continue
        pg = page_of.get(f, -1)
        if per_page[pg] >= 2:
            continue
        picked.append((f, s, why))
        per_page[pg] += 1
        taken.add(f)
        if len(picked) >= 10:
            break
    seeds[person] = picked
    print('%-4s 命中 %d 张 → 选 %d 张（分差 %.1f–%.1f）'
          % (person, len(scored), len(picked),
             picked[-1][1] if picked else 0, picked[0][1] if picked else 0))

json.dump({p: [{'file': f, 'score': round(s, 2), 'page': page_of.get(f),
                 'desc': desc_of.get(f, ''), 'why': why,
                 'confirmed_panel': panel_of(f) in confirmed.get(p, set())}
                for f, s, why in seeds[p]] for p in PEOPLE},
          open('data/truth_seeds.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 出图
CELL = 150
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    font = small = ImageFont.load_default()

W = 210 + CELL * 10
H = (CELL + 52) * len(PEOPLE)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for person in PEOPLE:
    d.text((6, y + 6), person, fill=(20, 20, 20), font=font)
    d.text((6, y + 34), '★ = 该格你确认过', fill=(170, 120, 40), font=small)
    d.text((6, y + 54), '共 %d 张（互斥）' % len(seeds[person]),
           fill=(110, 110, 110), font=small)
    x = 210
    for f, s, why in seeds[person]:
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            im.thumbnail((CELL - 10, CELL - 40))
            sheet.paste(im, (x + 5, y + 4))
        if panel_of(f) in confirmed.get(person, set()):
            d.rectangle([x + 2, y + 2, x + CELL - 4, y + CELL - 36],
                        outline=(230, 160, 30), width=3)
        d.text((x + 5, y + CELL - 32), 'p%d  %.1f' % (page_of.get(f, 0), s),
               fill=(120, 120, 120), font=small)
        d.text((x + 5, y + CELL - 16), (desc_of.get(f) or '')[:13],
               fill=(90, 90, 90), font=small)
        x += CELL
    d.line([(0, y + CELL + 44), (W, y + CELL + 44)], fill=(232, 232, 232))
    y += CELL + 52

sheet.save('data/tmp/seeds.jpg', quality=93)
print('-> data/tmp/seeds.jpg', sheet.size)
print('-> data/truth_seeds.json')
