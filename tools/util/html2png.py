# -*- coding: utf-8 -*-
"""任意 HTML → 整页 PNG（系统 Edge/Chrome 无头截图 + 量化）。

用法：python tools/util/html2png.py 文件.html [...]
输出：与 html 同级的 png/<名字>.png（超高自动分页 _pN）
"""
import os
import sys

os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

BROWSERS = [r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']


def render(html_path, scale=1.5, width=1300, max_css_h=7400):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    title = os.path.splitext(os.path.basename(html_path))[0]
    outdir = os.path.join(os.path.dirname(html_path) or '.', 'png')
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, title)
    exe = next((b for b in BROWSERS if os.path.exists(b)), None)
    parts = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        page = b.new_page(viewport={'width': width, 'height': 1200},
                          device_scale_factor=scale)
        page.goto('file:///' + os.path.abspath(html_path).replace('\\', '/'))
        page.wait_for_timeout(600)
        total = int(page.evaluate('document.body.scrollHeight'))
        if total <= max_css_h:
            p = base + '.png'
            page.screenshot(path=p, full_page=True)
            parts = [p]
        else:
            h = 7000
            n = (total + h - 1) // h
            for i in range(n):
                p = '%s_p%d.png' % (base, i + 1)
                page.screenshot(path=p, full_page=True,
                                clip={'x': 0, 'y': i * h, 'width': width,
                                      'height': min(h, total - i * h)})
                parts.append(p)
        b.close()
    for p in parts:
        im = Image.open(p).convert('RGB')
        im.quantize(colors=128, method=Image.MEDIANCUT).save(p, optimize=True)
        print('-> %s  %s  (%.0f KB)' % (p, im.size, os.path.getsize(p) / 1024))


if __name__ == '__main__':
    for a in sys.argv[1:]:
        if a.endswith('.html') and os.path.exists(a):
            render(a)
