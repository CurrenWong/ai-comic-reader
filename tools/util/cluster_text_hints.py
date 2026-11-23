# -*- coding: utf-8 -*-
"""为未确认大簇提取文字线索（来自 heads_full.jsonl 的 VLM 描述）。

产物：chars/头图聚类/簇描述摘要.md
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = (h.get('desc') or '').strip()

# 关键词表（颜色 / 发型 / 配饰 / 五官）
KW = {
    '发色': ['黑发', '深蓝', '深青', '深灰', '深棕', '深紫', '深绿', '蓝色发', '青蓝',
             '浅蓝', '银', '白发', '金', '棕', '灰', '绿', '紫', '红', '粉', '橙',
             '深色', '浅色'],
    '发型': ['短发', '长发', '中长发', '束髻', '发髻', '马尾', '双马尾', '辫', '刘海',
             '卷发', '齐耳', '披散', '光头', '寸头', '丸子头', '刘海遮'],
    '瞳色': ['瞳', '绿瞳', '蓝瞳', '紫瞳', '金瞳', '红瞳', '浅绿', '浅蓝', '深蓝瞳'],
    '配饰': ['耳', '发饰', '发绳', '红绳', '头巾', '布带', '额带', '头带', '银饰',
             '项链', '围巾', '眼镜', '帽子', '花', '蝴蝶结', '辫绳', '卡片', '头冠'],
    '形态': ['猫', '兽', '耳朵', '角', '狐', '龙', '妖', '面罩', '绷带', '伤',
             '眼罩', '闭眼', '笑', '哭', '怒', '汗', '血'],
    '服饰': ['校服', '袍', '斗篷', '盔甲', '护甲', '衬衫', '马甲', '外套', '和服',
             '汉服', '披风', '领带', '制服'],
}

unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
unk = [c for c in unk if c['cluster'] != 1294]
unk.sort(key=lambda c: -c['n'])
top10 = unk[:10]

L = []
L.append('# 未确认大簇的文字线索\n')
L.append('图里看的是长相，这里是**每张头图的 VLM 描述**里反复出现的词 '
         '（我没法看图，只能读文字）。判断时两边对照着看。\n')

for i, c in enumerate(top10, 1):
    fs = sorted(c['files'])
    ds = [desc_of.get(f, '') for f in fs]
    cnt = {g: Counter() for g in KW}
    for d in ds:
        for g, ws in KW.items():
            for w in ws:
                if w in d:
                    cnt[g][w] += 1
    L.append('\n## %d. 簇 %d —— %d 张，跨 %d 页，起 p%d\n'
             % (i, c['cluster'], c['n'], len(c['pages']), c['pages'][0]))
    L.append('\n**页码**：%s\n'
             % ' '.join('p%d' % p for p in c['pages']))
    for g in ['发色', '发型', '瞳色', '配饰', '形态', '服饰']:
        if cnt[g]:
            L.append('- **%s**：%s' % (g, '、'.join('%s×%d' % (w, n) for w, n
                                                   in cnt[g].most_common(6))))
    L.append('- **代表描述**：')
    for d in sorted(set(ds), key=lambda x: -len(x) if x else 0)[:3]:
        if d:
            L.append('    - %s' % d[:160])

io.open('chars/头图聚类/簇描述摘要.md', 'w', encoding='utf-8').write('\n'.join(L))
print('-> chars/头图聚类/簇描述摘要.md')
print('\n'.join(L)[:2600])
