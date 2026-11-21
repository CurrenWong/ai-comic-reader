# -*- coding: utf-8 -*-
"""把 plan.html 的每个 section.page 渲染成移动端 PNG（750 CSS 宽 ×1.5 = 1125px）。"""
import asyncio, functools, http.server, os, socketserver, threading
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'png')
PORT = 8931
WIDTH, DSF = 750, 1.5


def serve(root, port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    class TS(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    httpd = TS(("127.0.0.1", port), functools.partial(Q, directory=root))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    os.makedirs(OUT, exist_ok=True)
    httpd = serve(HERE, PORT)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": WIDTH, "height": 1200}, device_scale_factor=DSF)
        await pg.goto("http://127.0.0.1:%d/plan.html" % PORT, wait_until="networkidle")
        await pg.wait_for_function("window.__mathDone === true", timeout=30000)
        await pg.wait_for_timeout(600)

        n = await pg.locator("section.page").count()
        names = await pg.eval_on_selector_all(
            "section.page", "els => els.map((e,i)=> e.dataset.name || String(i).padStart(2,'0'))")
        print("sections:", n)
        bad = []
        for i, nm in enumerate(names):
            el = pg.locator("section.page").nth(i)
            h = await el.evaluate("e => e.getBoundingClientRect().height")
            png = os.path.join(OUT, nm + ".png")
            await el.screenshot(path=png)
            im = Image.open(png).convert("RGB")
            if im.size[0] != int(WIDTH * DSF):
                im = im.resize((int(WIDTH * DSF), round(im.size[1] * WIDTH * DSF / im.size[0])), Image.LANCZOS)
            im.save(png, optimize=True)
            flag = "" if h <= 1500 else "  <-- 偏长"
            if h > 1500:
                bad.append(nm)
            print("  %-14s css_h=%4d  %dx%d  %5.0f KB%s" % (nm, h, im.size[0], im.size[1],
                                                            os.path.getsize(png) / 1024, flag))
        # 内容溢出检测：文字是否被裁
        over = await pg.evaluate("""() => Array.from(document.querySelectorAll('section.page'))
            .map((e,i)=>({i, sh:e.scrollHeight, ch:e.clientHeight}))
            .filter(o=>o.sh - o.ch > 2)""")
        print("溢出段落:", over)
        await b.close()
    httpd.shutdown()
    if bad:
        print("注意：这些页较高，手机上偏长 ->", bad)


asyncio.run(main())
