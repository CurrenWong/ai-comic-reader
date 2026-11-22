# -*- coding: utf-8 -*-
"""修 step04 / step06 的坐标处理，使新数据一律 0-1000 归一化。"""
import io

ROOT = r'D:\Project\AI_comic_reader'

# ---- step04：读入时统一换算 ----
P = ROOT + r'\tools\pipeline\step04_bubbles.py'
s = io.open(P, encoding='utf-8').read()

if 'import coords' not in s:
    s = s.replace('import json\n', 'import json\n\nimport coords\n', 1)

s = s.replace("""        bubbles = cluster(o['lines']) if o else []""",
              """        W, H = e['size']
        bubbles = cluster(o['lines']) if o else []
        for b in bubbles:                      # OCR 是页面 1× 像素 → 0-1000
            if b.get('box'):
                b['box'] = coords.px_to_1000(b['box'], W, H, 1.0)""")

s = s.replace("""        panels = []
        if v:
            panels = v['vlm'].get('panels') or []""",
              """        panels = []
        if v:
            panels = v['vlm'].get('panels') or []
            for pn in panels:                  # 模型给的是页面 ×3 像素 → 0-1000
                if pn.get('bbox'):
                    pn['bbox'] = coords.px_to_1000(pn['bbox'], W, H, 3.0)""")
io.open(P, 'w', encoding='utf-8').write(s)
print('step04 已修：', 'px_to_1000' in s)

# ---- step06：头框按「格图 ×3 像素」解析 ----
Q = ROOT + r'\tools\pipeline\step06_heads.py'
t = io.open(Q, encoding='utf-8').read()
if 'resolve' not in t:
    t = t.replace("""        hc = big.crop((int(bb[0] / 1000 * big.size[0]), int(bb[1] / 1000 * big.size[1]),
                       int((bb[0] + bb[2]) / 1000 * big.size[0]),
                       int((bb[1] + bb[3]) / 1000 * big.size[1])))""",
                  """        # 模型返回的是 big 的像素坐标；若数值像归一化（≤1000 且不越界）则按归一化
        bw_, bh_ = big.size
        if bb[0] + bb[2] <= 1000.5 and bb[1] + bb[3] <= 1000.5 and bb[2] < bw_ * 0.9:
            x0 = bb[0] / 1000 * bw_
            y0 = bb[1] / 1000 * bh_
            x1 = (bb[0] + bb[2]) / 1000 * bw_
            y1 = (bb[1] + bb[3]) / 1000 * bh_
        else:
            x0, y0 = bb[0], bb[1]
            x1, y1 = bb[0] + bb[2], bb[1] + bb[3]
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(bw_, x1), min(bh_, y1)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        hc = big.crop((int(x0), int(y0), int(x1), int(y1)))""")
    io.open(Q, 'w', encoding='utf-8').write(t)
print('step06 已修：', 'x1 - x0 < 8' in t)
