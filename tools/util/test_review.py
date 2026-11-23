# -*- coding: utf-8 -*-
"""验证核对台：打开、填名字、点剔除、导出 JSON 是否正常。"""
import json
import os

from playwright.sync_api import sync_playwright

os.chdir(r'D:\Project\AI_comic_reader')
url = 'file:///' + os.path.abspath('chars/人物核对台.html').replace('\\', '/')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 1000})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(1500)

    cards = pg.locator('.card').count()
    people = pg.locator('#people .card').count()
    imgs = pg.locator('.thumb img').count()
    print('卡片 %d（已命名区 %d），缩略图 %d' % (cards, people, imgs))

    # 填一个名字
    pg.fill('input.name[data-c="K001"]', '测试名')
    pg.wait_for_timeout(400)
    # 剔除一张
    pg.locator('button.x').first.click()
    pg.wait_for_timeout(400)
    pg.click('#exp')
    pg.wait_for_timeout(400)
    out = json.loads(pg.input_value('#out'))
    print('导出 names:', out['names'])
    print('导出 exclude 键:', list(out['exclude'].keys()),
          '张数:', [len(v) for v in out['exclude'].values()])
    pg.screenshot(path='data/tmp/review_page.png')
    print('错误:', errs or '无')
    b.close()
