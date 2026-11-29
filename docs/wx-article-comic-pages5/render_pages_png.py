#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 article.html 每个 section 渲染成 PNG（微信竖版长图用）。

用法：python render_pages_png.py
约定：HTML 里 <section class="page" data-name="xx"> 按 data-name 命名输出。
"""
import asyncio
import functools
import http.server
import os
import socketserver
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, 'article.html')
OUT = os.path.join(HERE, 'pages')
PORT = 8813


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


async def wait_images(pg, tries=3):
    broken = []
    for attempt in range(tries):
        try:
            await pg.wait_for_function(
                'Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)',
                timeout=20000)
        except Exception:
            pass
        broken = await pg.evaluate(
            'Array.from(document.images).filter(i=>!i.complete||i.naturalWidth===0)'
            '.map(i=>i.getAttribute("src"))')
        if not broken:
            return []
        print('   [retry %d] not ready: %s' % (attempt + 1, broken))
        await pg.reload(wait_until='networkidle')
        await pg.wait_for_timeout(1200)
    return broken


async def main():
    os.makedirs(OUT, exist_ok=True)
    httpd = serve(HERE, PORT)
    from playwright.async_api import async_playwright
    from PIL import Image

    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            pg = await b.new_page(viewport={'width': 1080, 'height': 1400},
                                  device_scale_factor=2)
            await pg.goto('http://127.0.0.1:%d/article.html' % PORT, wait_until='networkidle')
            await pg.wait_for_function('window.__mathDone === true', timeout=60000)
            await pg.wait_for_timeout(1200)

            n_katex = await pg.locator('.katex').count()
            raw = await pg.evaluate('document.body.innerText.includes("$$")')
            print('katex 节点: %d | 残留 $$: %s' % (n_katex, raw))
            if raw:
                raise SystemExit('仍有未渲染的 $$')

            broken = await wait_images(pg)
            if broken:
                raise SystemExit('图片仍加载失败: %s' % broken)
            print('图片全部就绪：%d 张' % await pg.locator('img').count())

            names = await pg.eval_on_selector_all(
                'section.page',
                'els => els.map((e,i)=>e.dataset.name || String(i).padStart(2,"0"))')
            # 清理不属于当前章节的旧产物，避免旧文件混进交付包
            import glob
            keep = set(names)
            for old in glob.glob(os.path.join(OUT, '*')):
                stem, ext = os.path.splitext(os.path.basename(old))
                if ext.lower() in ('.png', '.jpg') and not stem.startswith('_') \
                        and stem not in keep:
                    os.remove(old)
                    print('   [clean] removed stale %s' % os.path.basename(old))
            print('sections: %d' % len(names))
            for i, nm in enumerate(names):
                png = os.path.join(OUT, nm + '.png')
                await pg.locator('section.page').nth(i).screenshot(path=png)
                im = Image.open(png).convert('RGB')
                if im.size[0] != 1080:
                    im = im.resize((1080, int(im.size[1] * 1080 / im.size[0])), Image.LANCZOS)
                    im.save(png)
                im.save(os.path.join(OUT, nm + '.jpg'), 'JPEG', quality=88, optimize=True)
                print('  %-16s %dx%d  %.0f KB' % (nm, im.size[0], im.size[1],
                                                 os.path.getsize(png) / 1024))
            await b.close()
    finally:
        httpd.shutdown()


asyncio.run(main())
