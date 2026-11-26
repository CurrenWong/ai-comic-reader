# -*- coding: utf-8 -*-
"""HTML → PNG（复用 md2png 的浏览器配置），用于方案图/剧情卡出图。
用法：python tools/util/html2png.py docs/xxx.html [输出名]
"""
import io
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

BROWSERS = [
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
]


def render(html_path, out=None, scale=1.4, page_h=7600):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    html_path = os.path.abspath(html_path)
    base = out or os.path.splitext(html_path)[0]
    exe = next((b for b in BROWSERS if os.path.exists(b)), None)
    parts = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        page = b.new_page(viewport={'width': 1180, 'height': 1200},
                          device_scale_factor=scale)
        page.goto('file:///' + html_path.replace('\\', '/'))
        page.wait_for_timeout(600)
        total = int(page.evaluate('document.body.scrollHeight'))
        if total <= page_h:
            p = base + '.png'
            page.screenshot(path=p, full_page=True)
            parts = [p]
        else:
            n = (total + page_h - 1) // page_h
            for i in range(n):
                p = '%s_p%d.png' % (base, i + 1)
                page.screenshot(path=p, full_page=True,
                                clip={'x': 0, 'y': i * page_h, 'width': 1180,
                                      'height': min(page_h, total - i * page_h)})
                parts.append(p)
        b.close()
    for p in parts:
        im = Image.open(p).convert('RGB')
        im.quantize(colors=200, method=Image.MEDIANCUT).save(p, optimize=True)
        print('-> %s  %s  (%.0f KB)' % (os.path.relpath(p, ROOT), im.size,
              os.path.getsize(p) / 1024))
    if len(parts) > 1:
        z = base + '_全%d页.zip' % len(parts)
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
            for p in parts:
                f.write(p, os.path.basename(p))
        print('-> %s  (%.0f KB)' % (os.path.relpath(z, ROOT), os.path.getsize(z) / 1024))
    return parts


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        raise SystemExit('用法: python tools/util/html2png.py <file.html>')
    for a in args:
        if a.endswith('.html') and os.path.exists(a):
            render(a)
