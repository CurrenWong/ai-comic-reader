# -*- coding: utf-8 -*-
"""人头裁框坐标解析（step06 与 repair_heads 共用）。

结论（离线实测 93 个裁框）：模型虽然被要求输出 0-1000 归一化，
实际返回的是**输入图的像素坐标**。按 /1000 处理会把框移出画面，
PIL 用黑色填充 —— 这就是裁图里大片纯黑的来源。

策略：
  1. 若像素解释落在图内（越界 < 1.5%），用像素解释；
  2. 否则退回 0-1000 归一化，并夹到边界内。
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _clip_over(x0, y0, x1, y1, bw, bh):
    """越界比例（0 = 完全在图内）。"""
    ox = (max(0.0, -x0) + max(0.0, x1 - bw)) / max(1.0, x1 - x0)
    oy = (max(0.0, -y0) + max(0.0, y1 - bh)) / max(1.0, y1 - y0)
    return ox + oy


def resolve(bb, bw, bh, tol=0.015):
    """bb=[x,y,w,h]；bw/bh = big 图尺寸。返回 ((x0,y0,x1,y1), 'bigpx'|'norm1000')。"""
    x, y, w, h = bb

    px = (x, y, x + w, y + h)
    if _clip_over(*px, bw, bh) <= tol and px[2] > 8 and px[3] > 8:
        return (int(px[0]), int(px[1]), int(px[2]), int(px[3])), 'bigpx'

    nm = (x / 1000.0 * bw, y / 1000.0 * bh,
          (x + w) / 1000.0 * bw, (y + h) / 1000.0 * bh)
    x0, y0 = max(0.0, nm[0]), max(0.0, nm[1])
    x1, y1 = min(float(bw), nm[2]), min(float(bh), nm[3])
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None, 'norm1000'
    return (int(x0), int(y0), int(x1), int(y1)), 'norm1000'


def crop_head(page_file, panel_bbox, bb):
    """从原页面按 panel_bbox 取格 → 3× 放大 → 按 bb 切头。返回 (Image|None, 约定)。"""
    im = Image.open(os.path.join(ROOT, page_file)).convert('RGB')
    W, H = im.size
    x, y, w, h = panel_bbox
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    bw, bh = panel.size[0] * 3, panel.size[1] * 3
    big = panel.resize((bw, bh), Image.LANCZOS)
    box, conv = resolve(bb, bw, bh)
    if not box:
        return None, conv
    return big.crop(box), conv
