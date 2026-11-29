# -*- coding: utf-8 -*-
"""用 Playwright 渲染 cover.html 成 cover.png（900×383，2 倍超采样后降采样）。"""
import asyncio
import functools
import http.server
import os
import socketserver
import threading

ART = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
PORT = 8831


def serve(root, port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    class TS(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    httpd = TS(('127.0.0.1', port), functools.partial(Q, directory=root))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    httpd = serve(ART, PORT)
    from playwright.async_api import async_playwright
    from PIL import Image
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={'width': 900, 'height': 383}, device_scale_factor=2)
            await pg.goto('http://127.0.0.1:%d/cover.html' % PORT, wait_until='networkidle')
            await pg.wait_for_timeout(500)
            raw = os.path.join(ART, 'cover_2x.png')
            await pg.screenshot(path=raw)
            await b.close()
        im = Image.open(raw).convert('RGB').resize((900, 383), Image.LANCZOS)
        im.save(os.path.join(ART, 'cover.png'), 'PNG')
        im.save(os.path.join(ART, 'cover.jpg'), 'JPEG', quality=88, optimize=True)
        os.remove(raw)
    finally:
        httpd.shutdown()

    p = os.path.join(ART, 'cover.png')
    im = Image.open(p).convert('RGB')
    px = im.load()
    n = ink = 0
    for y in range(0, 383, 2):
        for x in range(0, 900, 2):
            r, g, b = px[x, y]
            n += 1
            if not (r > 245 and g > 240 and b > 235):
                ink += 1
    print('cover.png %dx%d %.0f KB 非背景像素 %.2f%% → %s'
          % (im.size[0], im.size[1], os.path.getsize(p) / 1024, ink / n * 100,
             '✅ 有内容' if ink / n > 0.01 else '❌ 仍空白'))
    print('cover.jpg %.0f KB（公众号封面需 <64KB）'
          % (os.path.getsize(os.path.join(ART, 'cover.jpg')) / 1024))


asyncio.run(main())
