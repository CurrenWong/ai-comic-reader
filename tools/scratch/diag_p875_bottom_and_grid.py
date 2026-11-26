# -*- coding: utf-8 -*-
"""① 对 p875 页底未覆盖区做检测，看能不能切出 p11 那个头（用户说是玄离）
   ② 量化「格划分覆盖」在全书的普遍性：每页 coverage / 页底未覆盖高度"""
import io
import json
import os
import sys
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
from PIL import Image  # noqa: E402
import step06_heads as S  # noqa: E402

# ---- ① 页底补切 ----
PG = 875
C = {int(k): v for k, v in json.load(io.open('data/tmp/interp5/c_layer.json',
                                            encoding='utf-8')).items()}
ent = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
im = Image.open(ent[PG]['file']).convert('RGB')
W, H = im.size
p = next(x for x in C[PG]['people'] if x.get('ref') == 'p11')
x0, y0, x1, y1 = [float(v) for v in p['bbox']]
pad = 40
reg = (max(0, x0 - pad), max(0, y0 - pad), min(1000, x1 + pad), min(1000, y1 + pad))
crop = im.crop((int(reg[0] / 1000 * W), int(reg[1] / 1000 * H),
                int(reg[2] / 1000 * W), int(reg[3] / 1000 * H)))
big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
bw, bh = big.size
print('① p11 区域补切：页 %.0f-%.0f%% 区，裁出 %s → ×3 = %dx%d'
      % (reg[1] / 10, reg[3] / 10, crop.size, bw, bh))
boxes, scores = S.detect_tiled(big, 0.25)
print('   YOLO 候选 %d 个：' % len(boxes))
for (a, b, c, d), sc in sorted(zip(boxes, scores), key=lambda t: -t[1]):
    ar = max(c, d) / max(1.0, min(c, d))
    area = c * d / float(bw * bh)
    ok = not (c < 14 or d < 14 or ar > 2.2 or area > 0.5)
    print('     [%4d,%4d,%4d,%4d] sc=%.2f 宽高比%.2f 面积%.2f → %s'
          % (a, b, c, d, sc, ar, area, '通过' if ok else '被过滤(面积>0.5 = 大特写)'))
kept = S.filter_boxes(boxes, scores, bw, bh)
print('   过滤后 %d 个：%s' % (len(kept), [(k[0], k[1], k[2] - k[0], k[3] - k[1],
                                         round(k[4], 2)) for k in kept]))
if kept:
    a, b, c, d, sc = kept[0]
    hc = big.crop((a, b, c, d))
    os.makedirs('chars/temp/heads_v4', exist_ok=True)
    out = 'chars/temp/heads_v4/0875_5_1.jpg'
    hc.save(out, quality=93)
    # 换算回页面归一化，便于核对位置
    nx = reg[0] + (a / bw) * (reg[2] - reg[0])
    ny = reg[1] + (b / bh) * (reg[3] - reg[1])
    nw = (c / bw) * (reg[2] - reg[0])
    nh = (d / bh) * (reg[3] - reg[1])
    print('   -> 保存 %s %s ｜ 页面位置 [%.0f,%.0f,%.0f,%.0f]（p11 是 [%.0f,%.0f,%.0f,%.0f]）'
          % (out, hc.size, nx, ny, nw, nh, x0, y0, x1, y1))

# ---- ② 全库格覆盖 ----
print('\n② 全库格划分覆盖（panels.jsonl）')
rows = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
cov, bottom = [], []
for r in rows:
    ps = [q for q in (r.get('panels') or []) if q.get('bbox')]
    if not ps:
        continue
    a = sum(q['bbox'][2] * q['bbox'][3] for q in ps) / 1e6      # bbox 是 x,y,w,h
    mx = max(q['bbox'][1] + q['bbox'][3] for q in ps)
    cov.append(a)
    bottom.append(mx)
import statistics
print('   有格的页 %d ｜ 格面积占比 中位 %.0f%% 均值 %.0f%%'
      % (len(cov), 100 * statistics.median(cov), 100 * statistics.mean(cov)))
print('   格覆盖到的最大 y（0-1000）中位 %d；**>940（即页底 6%% 没格）的页 %d 个 = %.0f%%**'
      % (statistics.median(bottom), sum(1 for v in bottom if v > 940),
         100 * sum(1 for v in bottom if v > 940) / len(bottom)))
print('   y 上限分布：%s' % Counter(int(v // 100 * 100) for v in bottom).most_common(6))
json.dump({'p875_p11_kept': len(kept), 'pages': len(cov),
           'median_cov': statistics.median(cov), 'median_bottom': statistics.median(bottom),
           'pages_bottom_gt940': sum(1 for v in bottom if v > 940)},
          io.open('data/tmp/grid_coverage.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
