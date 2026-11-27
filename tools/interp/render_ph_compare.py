# -*- coding: utf-8 -*-
"""p ↔ h 对照表：人物框裁片 与 它框内每个头框裁片 并排，附各自判定与证据强度。"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
PG = int(sys.argv[1] if len(sys.argv) > 1 else 957)
OUT = 'data/tmp/interp5c'
GATE = json.load(io.open('data/tmp/id_ens.jsonl.summary.json', encoding='utf-8'))['gate']
D = [m for m in json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
     if m['page'] == PG]
HENS = json.load(io.open(os.path.join(OUT, 'head_ens_all.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


page = Image.open(idx[PG]['file']).convert('RGB')
W0, H0 = page.size
rows = []
for m in sorted(D, key=lambda x: int(str(x.get('ref', 'p0'))[1:] or 0)):
    bb = m['bbox']
    crop = page.crop((int(bb[0] / 1000 * W0), int(bb[1] / 1000 * H0),
                      int(bb[2] / 1000 * W0), int(bb[3] / 1000 * H0)))
    heads = []
    for hh in m.get('heads_inside') or []:
        try:
            him = Image.open(hh['file']).convert('RGB')
        except Exception:
            continue
        heads.append((hh, him))
    rows.append((m, crop, heads))

PH, HH = 300, 240
pad = 14
maxw = 340 + max(1, max((len(h) for _, _, h in rows))) * (PH + 20) + 60
sheet = Image.new('RGB', (max(1500, maxw), 96 + len(rows) * (PH + 76)), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 12), 'p957：人物框 p# 与它框内的头框 h# —— 谁说了算？（实拍对照）', font=font(30, True),
       fill='black')
d.text((16, 52), '规则：先看 h（精确切出的头，域对）；h 没有判定时才退回 p 的"裁图判定"（域不对，弱证据）',
       font=font(19), fill=(30, 90, 170))
y = 96
for m, crop, heads in rows:
    ident_txt = m.get('label') or '未认出'
    src = m.get('identity_src') or '无'
    col = (20, 140, 80) if src == '头框' else ((190, 110, 20) if src == '裁图' else (130, 140, 150))
    d.rectangle([12, y + 34, 12 + 330, y + PH + 34], outline=col, width=3)
    im = crop.resize((min(320, PH), min(PH, int(crop.size[1] * min(320, crop.size[0]) / crop.size[0])))
                     if crop.size[0] else (10, 10), Image.LANCZOS)
    im = crop.copy()
    s = min(320 / max(1, im.size[0]), PH / max(1, im.size[1]))
    im = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.LANCZOS)
    sheet.paste(im, (18, y + 36))
    d.text((14, y), '%s 结论=%s（来源 %s）｜ 旧口径裁图猜测=%s（已废弃，不作结论）'
           % (m.get('ref'), ident_txt, src, m.get('crop_char') or '无'),
           font=font(20, True), fill=col)
    x = 360
    if not heads:
        d.text((x, y + 60), '框内没有头框（C 框太粗或头检测漏检）', font=font(20), fill=(150, 60, 60))
    for hh, him in heads:
        vtxt = hh.get('why') or '?'
        v = hh.get('verdict')
        hcol = (20, 90, 190) if v else (150, 30, 160)
        d.rectangle([x, y + 34, x + PH, y + 34 + HH], outline=hcol, width=3)
        s = min(PH / max(1, him.size[0]), HH / max(1, him.size[1]))
        him2 = him.resize((max(1, int(him.size[0] * s)), max(1, int(him.size[1] * s))),
                          Image.LANCZOS)
        sheet.paste(him2, (x + (PH - him2.size[0]) // 2, y + 34 + (HH - him2.size[1]) // 2))
        d.text((x, y), '%s %s' % (hh['tag'], v if v else '未认出'), font=font(20, True), fill=hcol)
        d.text((x, y + 22), vtxt[:34], font=font(15), fill=(90, 90, 90))
        x += PH + 20
    y += PH + 76
p = os.path.join(OUT, 'p%04d_p与h对照.jpg' % PG)
sheet.save(p, quality=88)
print('-> %s %s %d KB' % (p, sheet.size, os.path.getsize(p) // 1024))
print('门限参考：', {k: round(v, 3) for k, v in GATE.items()})
