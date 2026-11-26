# -*- coding: utf-8 -*-
"""新认出头图的确认回路：① 出带编号的确认图（每角色分页）② 机读清单 ③ 判定灌回脚本。

规则 = step06b 标定过的：类锚点 top3 余弦均值，τ=0.90（229 条留一：判对 89.5%、精度 97.1%）
输出：
  data/tmp/newheads/<角色>_第N页.jpg   编号图（12 列 × 12 行 = 144/页）
  data/tmp/newheads/items.jsonl        编号 → 文件/角色/分数/页
  docs/新认出头图确认清单.md            人读清单 + 回话格式
  tools/scratch/apply_head_verdicts.py 判定灌回（含重渲染、复验）
"""
import io
import json
import os
import zipfile
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/newheads'
os.makedirs(OUT, exist_ok=True)
TAU = 0.90
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CHARS = sorted({str(p) for p in T['person']})
IDX = {c: np.array([i for i, f in enumerate(hf) if ident.get(f) == c]) for c in CHARS}
print('锚点池：%s' % {c: len(v) for c, v in IDX.items()})

# 只跑未标注的头（已标注的走留一，另有 verify_siglip 负责）
new = defaultdict(list)
for i, f in enumerate(hf):
    if f in ident:
        continue
    sc = {c: float(np.sort(H[IDX[c]] @ H[i])[-3:].mean()) for c in CHARS}
    b = max(sc, key=sc.get)
    if sc[b] >= TAU:
        new[b].append((round(sc[b], 3), f))
tot = sum(len(v) for v in new.values())
print('新认出（不在真值表内、τ≥%.2f）：%d 张 %s'
      % (TAU, tot, {c: len(new[c]) for c in CHARS}))

cols, cell, pad = 12, 118, 4
per_sheet = cols * 12


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


f_t, f_s = font(26, True), font(12, True)
items, sheets = [], []
for c in CHARS:
    lst = sorted(new[c], reverse=True)
    for k, (score, f) in enumerate(lst):
        items.append({'id': '%s%04d' % (c, k + 1), 'char': c, 'score': score,
                      'file': f, 'page': int(os.path.basename(f)[:4]),
                      'desc': None})
    for p0 in range(0, len(lst), per_sheet):
        chunk = lst[p0:p0 + per_sheet]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * (cell + pad) + 16, rows * (cell + 30) + 46), 'white')
        d = ImageDraw.Draw(sheet)
        d.text((10, 8), '%s：新认出第 %d–%d 张（共 %d 张，按分数降序 ｜ 规则 τ=0.90）'
               % (c, p0 + 1, p0 + len(chunk), len(lst)), font=f_t, fill=(20, 20, 20))
        d.text((10, 26), '回话格式：%s 3,7 = 不是 ／ %s 12 = 老君 ／ 全对就不用回'
               % (c, c), font=f_t, fill=(150, 40, 40))
        for j, (score, f) in enumerate(chunk):
            r, cc = divmod(j, cols)
            ox, oy = 12 + cc * (cell + pad), 46 + r * (cell + 30)
            try:
                im = Image.open(f).convert('RGB')
                s = cell / max(im.size)
                sheet.paste(im.resize((max(1, int(im.size[0] * s)),
                                       max(1, int(im.size[1] * s)))), (ox, oy))
            except Exception:
                continue
            d.rectangle([ox - 1, oy - 1, ox + cell, oy + cell],
                        outline=(190, 60, 60) if score < 0.93 else (30, 110, 60), width=2)
            d.text((ox, oy + cell + 2), '%s%04d %.2f p%d'
                   % (c, p0 + j + 1, score, int(os.path.basename(f)[:4])), font=f_s,
                   fill=(30, 30, 30))
        p = os.path.join(OUT, '%s_第%d页.jpg' % (c, p0 // per_sheet + 1))
        sheet.save(p, quality=84)
        sheets.append(p)
        print('  -> %s %s（%d 张）' % (p, sheet.size, len(chunk)))

with io.open(os.path.join(OUT, 'items.jsonl'), 'w', encoding='utf-8') as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + '\n')
z = os.path.join(OUT, '新认出头图确认包.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
    for p in sheets:
        zf.write(p, os.path.basename(p))
    zf.write(os.path.join(OUT, 'items.jsonl'), 'items.jsonl')


def load(path=None):
    with io.open(path or os.path.join(OUT, 'items.jsonl'), encoding='utf-8') as fh:
        return [json.loads(l) for l in fh if l.strip()]


md = ['# 新认出头图确认清单（待你判定）', '',
      '> 来源：全库 3414 张头图里**不在真值表**、且按标定规则（类锚点 top3 均值，τ=0.90）'
      '被认出的 %d 张。' % tot,
      '> 规则同域留一实测：判对 89.5% / 精度 97.1% / 串角色 2.6%（错分几乎全在 老君↔无限）。',
      '> 边框颜色：**绿=高分（≥0.93，更可信）· 红=刚过线（0.90–0.93，更可能错）**。', '',
      '## 分量', '']
for c in CHARS:
    md.append('- **%s** %d 张（%s）' % (c, len(new[c]),
                                     '图：' + '、'.join(os.path.basename(p) for p in sheets
                                                       if p.startswith(OUT + '\\' + c))))
md += ['', '## 回话格式（三种都认）', '', '```',
       '清凝 3,7,12 = 不是        # 这几张不是清凝（可能是别人/画错/不是头）',
       '无限 5 = 老君             # 这张其实是老君',
       '清凝 全对                 # 这一组都确认（我会整组入表）',
       '```', '',
       '## 判定灌回后我会做的事', '',
       '1. `是/全对` → 写进 `data/truth_final.json`（source=用户确认）→ 锚点池扩大；',
       '2. `不是/改成别人` → 不改表，或改到正确角色名下；',
       '3. 重跑 `verify_siglip.py` + 渲染真值表，并把 D 层（解读流程）重跑一遍看命中率涨幅。', '',
       '## 清单（前 40 行示例，完整见 items.jsonl）', '',
       '| 编号 | 角色 | 分数 | 页 | 文件 |', '|---|---|---|---|---|']
for it in items[:40]:
    md.append('| %s | %s | %.3f | p%d | %s |' % (it['id'], it['char'], it['score'],
                                                it['page'], it['file']))
io.open('docs/新认出头图确认清单.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print('清单 -> docs/新认出头图确认清单.md（%d 条）｜ 图 %d 页 ｜ zip %d KB'
      % (len(items), len(sheets), os.path.getsize(z) // 1024))

apply_src = '''# -*- coding: utf-8 -*-
"""把「新认出头图确认清单」的判定灌回真值表。

用法：python tools/scratch/apply_head_verdicts.py 判定.json
判定.json（键=编号，也可用 "清凝 全对"）：
  {"清凝0003": "不是", "清凝0007": "不是", "无限0005": "老君", "玄离 全对": "确认"}
"""
import io
import json
import os
import subprocess
import sys
from collections import Counter

os.chdir(r'D:\\Project\\AI_comic_reader')
ITEMS = {it['id']: it for it in (json.loads(l) for l in
         io.open('data/tmp/newheads/items.jsonl', encoding='utf-8') if l.strip())}
verdict = json.load(io.open(sys.argv[1], encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
add, drop, retag = Counter(), Counter(), Counter()
whole = {k.split()[0]: v for k, v in verdict.items() if k.endswith('全对')}
for k, v in verdict.items():
    if k.endswith('全对'):
        for it in ITEMS.values():
            if it['char'] == k.split()[0] and v in ('确认', '是', '全对'):
                add[it['id']] = it
        continue
    it = ITEMS.get(k)
    if not it:
        print('  ! 未知编号 %s' % k)
        continue
    if v in ('不是', '否', '错'):
        drop[k] = it
    elif v in ('确认', '是', '对'):
        add[k] = it
    else:
        retag[k] = (it, v)


def put(char, f, page, desc):
    if char not in T['person']:
        print('  ! 未知角色 %s（跳过 %s）' % (char, f))
        return False
    v = T['person'][char]
    if f in v['files']:
        return False
    v['files'].append(f)
    v['entries'].append({'file': f, 'page': page, 'desc': desc,
                         'source': '用户确认(新认出头图)'})
    v['n'] = len(v['files'])
    v['pages'] = sorted({e['page'] for e in v['entries']})
    v['page_count'] = len(v['pages'])
    return True
n = 0
for k, it in list(add.items()) + [(k, v[0]) for k, v in retag.items()]:
    tgt = it['char'] if k in add else retag[k][1]
    if put(tgt, it['file'], it['page'], it.get('desc')):
        n += 1
T['total'] = sum(v['n'] for v in T['person'].values())
T['note'] = T.get('note', '') + ' ｜ 2026-11-26 灌入用户确认的新认出头图 %d 张' % n
for k, v in T['person'].items():
    v['n'] = len(v['files'])
    v['pages'] = sorted({e.get('page') for e in v['entries'] if e.get('page') is not None})
    v['page_count'] = len(v['pages'])
json.dump(T, io.open('data/truth_final.json', 'w', encoding='utf-8'), ensure_ascii=False,
          indent=1)
print('入表 %d 张 ｜ 否掉 %d ｜ 改判 %d' % (n, len(drop), len(retag)))
print('新口径：total=%d ｜ %s' % (T['total'], {k: v['n'] for k, v in T['person'].items()}))
for cmd in (['tools/util/render_truth_md.py'], ['tools/util/render_truth_final.py'],
            ['tools/util/verify_siglip.py']):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print('  %-34s rc=%d %s' % (cmd[0].split('/')[-1], r.returncode,
                                (r.stdout or '').strip().splitlines()[-1][:90]
                                if r.stdout else ''))
print('接着建议：python tools/pipeline/step06b_head_identity.py   # 重测身份覆盖')
'''
io.open('tools/scratch/apply_head_verdicts.py', 'w', encoding='utf-8').write(apply_src)
print('判定灌回脚本 -> tools/scratch/apply_head_verdicts.py')
