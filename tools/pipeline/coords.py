# -*- coding: utf-8 -*-
"""坐标换算统一层。

实测约定（2026-11-22）：
  · step02 OCR：坐标已除以 2，落在「页面 1×」像素
  · step03 格框：模型返回「页面 ×3」像素（页 518×751 → 1554×2253）
  · step06 头框：模型返回「格裁图 ×3」像素

统一目标：全部转成 0-1000 归一化（相对页面宽高），下游只认一种。
"""


def px_to_1000(box, W, H, k=1.0):
    """box=[x,y,w,h]，所在图像尺寸 W*k × H*k → 归一化 0-1000。"""
    x, y, w, h = box
    sx, sy = W * k / 1000.0, H * k / 1000.0
    return [round(x / sx, 1), round(y / sy, 1), round(w / sx, 1), round(h / sy, 1)]


def box_1000_to_px(box, W, H):
    """归一化 0-1000 → 页面像素。"""
    x, y, w, h = box
    return (int(x / 1000 * W), int(y / 1000 * H),
            int((x + w) / 1000 * W), int((y + h) / 1000 * H))


def looks_normalized(box, tol=1050):
    return max(box[0] + box[2], box[1] + box[3]) <= tol


def resolve(box, W, H, k_hint=3.0):
    """自动判定：已是 0-1000 就原样返回，否则按 k_hint 倍像素换算。

    返回 (归一化框, 采用的约定)。
    """
    if looks_normalized(box, 1050):
        return list(box), 'norm1000'
    return px_to_1000(box, W, H, k_hint), 'px_x%g' % k_hint
