# -*- coding: utf-8 -*-
"""用 Playwright 打开核对页并截图，验证渲染。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

from playwright.sync_api import sync_playwright

url = 'file:///' + os.path.abspath(os.path.join('chars', '人物核对.html')).replace('\\', '/')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 1000})
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(2500)
    pg.screenshot(path='data/tmp/viewer_top.png')
    n = pg.locator('section.card').count()
    thumbs = pg.locator('.thumb img').count()
    loaded = pg.evaluate("""() => {
        const im = [...document.querySelectorAll('.thumb img, img.rep')];
        return [im.length, im.filter(x => x.naturalWidth > 0).length];
    }""")
    print('卡片 %d 个，缩略图元素 %d，图片 元素/成功加载 = %s' % (n, thumbs, loaded))
    print('控制台错误:', errs[:5] or '无')
    b.close()
