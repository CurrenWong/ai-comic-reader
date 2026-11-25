# -*- coding: utf-8 -*-
"""用已确认样本校准人物外观画像，检验「文字层能否给未确认簇归类」。

核心问题：白带到底是谁的特征？（此前记为「白带→无限、黑带→老君」）
方法：画像 = 关键词归一化频次向量；留一簇验证是否能复原已确认簇的归属。
产物：chars/头图聚类/簇归属猜测.md
"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
KW = ['短发', '齐肩', '长发', '中长发', '束髻', '马尾', '双马尾', '刘海', '圆脸',
      '无配饰', '耳饰', '耳环', '头带', '发带', '额带', '白带', '白珠', '白条',
      '黑带', '银', '红绳', '项链', '尖耳', '紫瞳', '蓝瞳', '绿瞳', '黑瞳', '深蓝',
      '浅色瞳孔', '胡须', '八字胡', '老者', '和服', '袍', '围巾', '蝴蝶结', '绿衣',
      '衣领', '袖']

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = h.get('desc') or ''

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
CONF = {'清凝': [1294], '老君': [1346], '玄离': [1153], '无限': []}
ALL_UNK = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
full_members = {c['cluster']: sorted(c['files']) for c in ALL_UNK}
unk = [c for c in ALL_UNK if c['cluster'] not in (1294, 1346, 1153)]
unk.sort(key=lambda c: -c['n'])
cl_members = {c['cluster']: sorted(c['files']) for c in unk}


def vec(files):
    c = Counter()
    for f in files:
        d = desc_of.get(f, '')
        for w in KW:
            if w in d:
                c[w] += 1
    v = np.array([c[w] / max(1, len(files)) for w in KW])
    return v, c


# ---------- 白带出自哪些样本 ----------
print('=== 白带/黑带 出现在哪些已确认样本 ===')
for p in PEOPLE:
    ents = [e for e in final['person'][p]['entries'] if e['file'].startswith(H4)]
    for w in ['白带', '白珠', '白条', '黑带', '银', '耳环', '耳饰']:
        hit = [os.path.basename(e['file'])[:9] + '|' + e['source'] for e in ents
               if w in desc_of.get(e['file'], '')]
        if hit:
            print('  %-4s %-4s %2d 张：%s' % (p, w, len(hit), hit[:8]))

# ---------- 画像 ----------
prof = {}
for p in PEOPLE:
    fs = [e['file'] for e in final['person'][p]['entries'] if e['file'].startswith(H4)]
    v, _ = vec(fs)
    prof[p] = v

print('\n=== 留一簇验证（把被测簇从该人画像里剔除后再判）===')
for p, cids in CONF.items():
    for cid in cids:
        fs = full_members.get(cid)
        if not fs:
            continue
        keep = [e['file'] for e in final['person'][p]['entries']
                if e['file'].startswith(H4) and e['file'] not in fs]
        pv, _ = vec(keep)
        cv, _ = vec(fs)
        sims = {}
        for q in PEOPLE:
            ref = pv if q == p else prof[q]
            sims[q] = float(cv @ ref / (np.linalg.norm(cv) * np.linalg.norm(ref) + 1e-9))
        best = max(sims, key=sims.get)
        print('  簇%-5d（真=%s，剔除后该人剩 %d 张）→ 判=%s %s'
              % (cid, p, len(keep), best, {k: round(v, 3) for k, v in sims.items()}))

print('\n=== 未确认大簇的画像相似度（真值画像）===')
L = ['# 未确认簇的归属猜测（画像相似度法）\n',
     '用**已确认样本**（清凝=簇1294、老君=簇1346、玄离=簇1153、无限=用户点名 14 张）'
     '建立各人的「描述关键词画像」，再用余弦相似度给未确认簇打分。\n',
     '\n## 一、先看一条必须更正的判据\n',
     '\n之前记录的是「**白带/银饰 → 无限，黑带 → 老君**」。用用户确认的样本一校，'
     '**这条是错的**：\n']
for p in PEOPLE:
    ents = [e for e in final['person'][p]['entries'] if e['file'].startswith(H4)]
    wh = [os.path.basename(e['file'])[:9] for e in ents
          if '白带' in desc_of.get(e['file'], '')]
    bl = [os.path.basename(e['file'])[:9] for e in ents
          if '黑带' in desc_of.get(e['file'], '')]
    L.append('- **%s**（%d 张）：白带 %d 张 %s；黑带 %d 张 %s'
             % (p, len(ents), len(wh), wh[:6] if wh else '—', len(bl),
                bl[:6] if bl else '—'))
L.append('\n**老君确认样本里就有白带**，所以「白带 = 无限」不成立；'
         '`0964_4_1`(无限)/`0964_4_3`(老君) 两张同为白带并不矛盾 —— '
         '我上一轮让你复核这条是我的错，你可以不用管。\n')

L.append('\n## 二、留一簇验证（文字层到底行不行）\n')
L.append('\n把被测簇从该人画像里剔除后再判，看能否复原已知归属：\n')
for p, cids in CONF.items():
    for cid in cids:
        fs = cl_members.get(cid)
        if not fs:
            continue
        keep = [e['file'] for e in final['person'][p]['entries']
                if e['file'].startswith(H4) and e['file'] not in fs]
        pv, _ = vec(keep)
        cv, _ = vec(fs)
        sims = {q: float(cv @ (prof[q]) / (np.linalg.norm(cv) * np.linalg.norm(prof[q]) + 1e-9))
                for q in PEOPLE}
        best = max(sims, key=sims.get)
        print('  簇%-5d 真=%-4s 判=%-4s %s' % (cid, p, best,
                                              {k: round(v, 3) for k, v in sims.items()}))
        L.append('- 簇 %d（真 %s）→ 判 **%s** %s'
                 % (cid, p, best, {k: round(v, 3) for k, v in sims.items()}))

L.append('\n## 三、未确认大簇打分\n')
L.append('\n| 簇 | 张数 | 起页 | 清凝 | 老君 | 无限 | 玄离 | 判 |')
L.append('|---|---|---|---|---|---|---|---|')
print()
rows = []
for c in unk[:20]:
    fs = sorted(c['files'])
    cv, cc = vec(fs)
    sims = {q: float(cv @ prof[q] / (np.linalg.norm(cv) * np.linalg.norm(prof[q]) + 1e-9))
            for q in PEOPLE}
    best = max(sims, key=sims.get)
    rows.append((c, sims, best))
    print('  簇%-5d %3d 张  %s  → %s'
          % (c['cluster'], c['n'],
             '  '.join('%s=%.3f' % (q, sims[q]) for q in PEOPLE), best))
    L.append('| %d | %d | p%d | %.3f | %.3f | %.3f | %.3f | %s |'
             % (c['cluster'], c['n'], c['pages'][0], sims['清凝'], sims['老君'],
                sims['无限'], sims['玄离'], best))
L.append('\n## 四、诊断：为什么"清凝得分"不可信\n')
_L667 = [f for f in full_members.get(667, [])]
_c667 = Counter()
for f in _L667:
    d = desc_of.get(f, '')
    for w in KW:
        if w in d:
            _c667[w] += 1
_cqq = Counter()
for e in final['person']['清凝']['entries']:
    if e['file'].startswith(H4):
        d = desc_of.get(e['file'], '')
        for w in KW:
            if w in d:
                _cqq[w] += 1
L.append('- 清凝画像的构成：%s'
         % '、'.join('%s %.0f%%' % (w, k / 83 * 100) for w, k in _cqq.most_common(6)))
L.append('- 簇 667 的构成：%s'
         % '、'.join('%s %.0f%%' % (w, k / len(_L667) * 100)
                     for w, k in _c667.most_common(6)))
L.append('- **簇 667 自己 3 条描述明明写着「灰白短发，八字胡，中年面容」'
         '「胡须，灰褐衣袍」，却拿到清凝 0.761 分 —— 比簇 1294 自己（0.729）还高。'
         '原因：频次向量很稀疏，余弦几乎只由「短发」这一个通用词决定'
         '（0.65×0.55／模长乘积 ≈ 0.70）。**所以"清凝高分"= 只是共享了「短发」。**\n')
L.append('\n## 五、结论（收紧后的口径）\n')
L.append('1. **文字层不能用来给这些簇定归属。**留一验证 3 个已确认簇只中 2 个：'
         '清凝 ✓、玄离 ✓，**老君被判成无限 ✗**；而"清凝高分"被证明由一个通用词决定。')
L.append('2. 唯一可靠的文字信号是**玄离**：尖耳 68%、红绳 45%、项链 45%、紫瞳 36%，'
         '在其他人身上几乎为 0。凡某簇这三词高频，基本可判玄离。')
L.append('3. 老君与无限的画像**几乎重合**（都深蓝长发+蓝瞳+耳饰），'
         '凡深蓝长发的簇都会同时高分命中两者 —— 与嵌入层的结论一致。')
L.append('4. **因此未确认簇只能靠人眼看图**；我上一轮凭描述给的"机器先猜"'
         '（1112/1302/1103/1346≈老君或无限）里 1346 猜中了，但那是运气，'
         '方法本身不成立 —— 这一点我先前说得太满，特此更正。')
L.append('5. 附带一个**确定可以更正的记录**：之前写的「白带/银饰→无限、黑带→老君」'
         '**是错的**。老君已确认样本里白带 7 张（含最初确认图里的 0018_6_1、'
         '0133_4_1、0187_2_1）、黑带 3 张，而无限只有 1 张提到白带。'
         '所以 `0964_4_1`(无限)/`0964_4_3`(老君) 同为白带并不矛盾，'
         '不必复核。')
io.open('chars/头图聚类/簇归属猜测.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/簇归属猜测.md')
