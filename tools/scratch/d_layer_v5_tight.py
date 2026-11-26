# -*- coding: utf-8 -*-
"""D 层修正版（零 API 成本）：身份一律走 heads_v4 紧裁剪头图（域一致）。
  · heads_v4 的 3414 张嵌入已在库 → 身份检索不用重算、不用 torch
  · 每格列出该格的紧裁剪头图 + 传播法身份（留一 98.7%）
  · 与 VLM 的说话人指派并排对比，看分歧在哪
输出：印像 v5 + data/tmp/pilot5/d_v5.json
"""
import io
import json
import os
import re
import zipfile
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
anchors = [(e['file'], p, hidx[e['file']]) for p, v in T['person'].items()
           for e in v['entries'] if e['file'] in hidx]
pool_idx = np.array([a[2] for a in anchors])
pool_name = np.array([a[1] for a in anchors])
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))
PAGES = {r['page']: r for r in FIN}

# heads_v4: (页, 格) → 紧裁剪头图
hp = defaultdict(list)
for f in sorted(os.listdir('chars/temp/heads_v4')):
    m = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
    if m:
        hp[(int(m.group(1)), int(m.group(2)))].append('chars/temp/heads_v4/' + f)


def identity_of(path):
    """域一致的身份判定：全库最近邻 → 已命名直连 / 未命名则取它最近的已命名锚点（传播）"""
    i = hidx[path]
    s = H @ H[i]
    order = np.argsort(-s)
    for j in order[:5]:
        if hf[j] == path:
            continue
        nn = hf[j]
        if nn in ident:
            return ident[nn], float(s[j]), '直连 ' + os.path.basename(nn)
        s2 = H[j] @ H[pool_idx].T
        k = int(np.argmax(s2))
        if float(s2[k]) >= 0.70:
            return pool_name[k], float(s2[k]), '传播 %s→%s' % (
                os.path.basename(nn), os.path.basename(hf[pool_idx[k]]))
        return None, float(s2[k]), '传播弱 ' + os.path.basename(nn)
    return None, 0.0, '无'


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_s, f_t = font(21, True), font(14), font(15, True)
summary = {}
sheets = []
for r in FIN:
    pg = r['page']
    crops = r['crops']
    meta = [p for p in r['panels_meta'] if p.get('bbox')]
    vm = {str(p.get('panel')): p for p in (r['vlm'].get('panels') or [])}
    rec = []
    agree = Counter()
    for pi in range(1, len(crops) + 1):
        heads = hp.get((pg, pi), [])
        hs = []
        for hpth in heads:
            nm, sim, why = identity_of(hpth)
            hs.append({'file': hpth, 'name': nm, 'sim': round(sim, 3), 'why': why})
        vp = vm.get(str(meta[pi - 1].get('id')) if pi - 1 < len(meta) else str(pi)) or {}
        lines = [ln for ln in r['lines'] if ln['panel'] == pi]
        # VLM 说的说话人身份（走人物框那套，作为对照）
        spk = []
        for ln in lines:
            mp = next((p for p in r['persons']
                       if p['panel'] == pi and p['ref'] == ln.get('speaker_ref')), None)
            spk.append({'text': ln.get('text'), 'ref': ln.get('speaker_ref'),
                        'vlm_name': (mp or {}).get('final_name'),
                        'vlm_sim': (mp or {}).get('final_sim')})
        # 一致性：VLM 指的人是否落在本格紧裁剪头图的身份集合里
        hnames = [h['name'] for h in hs if h['name']]
        for s in spk:
            if s['vlm_name'] and s['vlm_name'] != '其他未知角色':
                agree['VLM身份在紧裁剪集合中' if s['vlm_name'] in hnames
                      else 'VLM身份不在紧裁剪集合'] += 1
        rec.append({'panel': pi, 'place': vp.get('place'), 'time': vp.get('time'),
                    'heads_tight': hs, 'lines': spk})
    summary[r['tag']] = {'page': pg, 'focus': r['focus'], 'panels': rec,
                         'agree': dict(agree)}
    # 印像
    cols, cw, ch = 2, 720, 560
    rowsn = (len(crops) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rowsn * ch + 78), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s   ｜ 身份改为「紧裁剪头图(域一致)」，不再用人物框裁头'
           % (r['tag'], pg, r['focus']), font=f_lab, fill='black')
    d.text((10, 40), '每格顶部一排小图 = heads_v4 的紧裁剪头图 + 传播法身份(相似度)；'
           '下方台词 = VLM 指派的说话人身份（作为对照）', font=f_s, fill=(110, 120, 132))
    d.text((10, 58), '一致性：%s' % ('，'.join('%s %d' % (k, v) for k, v in agree.items())
                                   or '—'), font=f_s, fill=(180, 60, 40))
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // cols, (pi - 1) % cols
        ox, oy = cc * cw, 78 + rr * ch
        hs = rec[pi - 1]['heads_tight']
        # 顶部头图条
        hx = ox + 12
        for h in hs[:6]:
            try:
                im = Image.open(h['file']).convert('RGB')
            except Exception:
                continue
            s2 = 64 / max(im.size)
            im2 = im.resize((max(1, int(im.size[0] * s2)), max(1, int(im.size[1] * s2))))
            sheet.paste(im2, (hx, oy + 8))
            d.text((hx, oy + 74), '%s' % (h['name'] or '?'), font=f_s,
                   fill=(200, 40, 30) if h['name'] else (140, 145, 155))
            d.text((hx, oy + 90), '%.2f' % h['sim'], font=f_s, fill=(120, 130, 145))
            hx += 78
        # 格图
        im = Image.open(crop).convert('RGB')
        sc = min((cw - 30) / im.size[0], (ch - 260) / im.size[1])
        im = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)))
        sheet.paste(im, (ox + 12, oy + 116))
        W0, H0 = im.size
        y = oy + 122 + H0
        pl = rec[pi - 1]
        d.text((ox + 14, y), '格%d  %s/%s' % (pi, pl['place'] or '?', pl['time'] or '?'),
               font=f_t, fill=(30, 50, 90))
        y += 22
        for s in pl['lines'][:3]:
            d.text((ox + 14, y), '▸ %s：「%s」' % (s['vlm_name'] or s['ref'] or '?',
                                                 (s['text'] or '')[:26]), font=f_s,
                   fill='black')
            y += 19
        for h in hs[:3]:
            d.text((ox + 14, y), '   %s ← %s' % (h['name'] or '未定', h['why'][:30]),
                   font=f_s, fill=(110, 120, 132))
            y += 19
    sp = os.path.join(OUT, '%s_v5.jpg' % r['tag'])
    sheet.save(sp, quality=92)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

json.dump(summary, io.open(os.path.join(OUT, 'd_v5.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
z = os.path.join(OUT, 'P0五页_紧裁剪头图版_v5.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))

print('\n=== 每页：紧裁剪头图给出的身份 vs VLM 说话人指派 ===')
tot = Counter()
for tag, v in summary.items():
    hn = Counter(h['name'] or '未定' for p in v['panels'] for h in p['heads_tight'])
    vn = Counter(s['vlm_name'] or '?' for p in v['panels'] for s in p['lines'])
    print('\n【%s】p%04d' % (tag, v['page']))
    print('  紧裁剪头图身份：%s' % dict(hn))
    print('  VLM 说话人指派：%s' % dict(vn))
    print('  一致性：%s' % v['agree'])
    for k, c in v['agree'].items():
        tot[k] += c
print('\n合计：%s' % dict(tot))
