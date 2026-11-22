# -*- coding: utf-8 -*-
"""验证：无簇人物（玄离/郑先生）是否出现在核对页。"""
import json
import os

from playwright.sync_api import sync_playwright

os.chdir(r'D:\Project\AI_comic_reader')
url = 'file:///' + os.path.abspath('chars/人物核对.html').replace('\\', '/')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 1050})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(1500)

    titles = pg.locator('section.card h2').all_inner_texts()
    names = [t.split('\n')[0].strip() for t in titles]
    print('已命名卡片：', names[:12])
    has_xl = any('玄离' in n for n in names)
    has_zz = any('郑先生' in n for n in names)
    print('玄离在页面上：', has_xl, '｜郑先生：', has_zz)

    n_imgs = pg.evaluate("""() => {
        const out = {};
        document.querySelectorAll('section.card').forEach(c => {
            const h = c.querySelector('h2').innerText.split('\\n')[0];
            out[h] = [c.querySelectorAll('.thumb img').length,
                      [...c.querySelectorAll('.thumb img')].filter(i => i.naturalWidth > 0).length];
        });
        return out;
    }""")
    for k, v in n_imgs.items():
        print('  %-8s 缩略图 %d，加载成功 %d' % (k, v[0], v[1]))
    print('页面错误：', errs or '无')
    b.close()
