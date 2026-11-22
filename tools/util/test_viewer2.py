# -*- coding: utf-8 -*-
"""验证核对页：未命名簇能显示、能点开、能改名。"""
import json
import os
import subprocess

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

subprocess.run(['C:\\Users\\curre\\.conda\\envs\\copaw\\python.exe',
                'tools/util/build_viewer.py'], check=True)

url = 'file:///' + os.path.abspath('chars/人物核对.html').replace('\\', '/')
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 1000})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(1200)

    named = pg.locator('section.card').count()
    pg.screenshot(path='data/tmp/v_all.png')

    # 切到未命名
    pg.click('#fUnnamed')
    pg.wait_for_timeout(800)
    unnamed = pg.locator('section.card').count()
    pg.screenshot(path='data/tmp/v_unnamed.png')

    # 点左侧第一个未命名簇
    pg.click('nav a[data-pid]:nth-of-type(1)')
    pg.wait_for_timeout(300)
    pg.locator('nav a[data-pid]').first.click()
    pg.wait_for_timeout(600)
    single = pg.locator('section.card').count()
    title = pg.locator('section.card h2').first.inner_text() if single else ''
    pg.screenshot(path='data/tmp/v_single.png')

    # 改名并导出，检查 rename 是否带上
    pg.fill('input[data-rename]', '试命名')
    pg.wait_for_timeout(200)
    pg.click('#exp')
    pg.wait_for_timeout(300)
    payload = json.loads(pg.input_value('#out'))

    print('全部视图卡片 %d；未命名视图卡片 %d；单簇视图卡片 %d（%s）'
          % (named, unnamed, single, title.split('\n')[0]))
    print('导出 rename：', payload.get('rename'))
    print('页面错误：', errs or '无')
    b.close()
