# -*- coding: utf-8 -*-
"""截图玄离卡片 + 测试无簇改名 dry-run。"""
import json
import os
import subprocess

from playwright.sync_api import sync_playwright

os.chdir(r'D:\Project\AI_comic_reader')
url = 'file:///' + os.path.abspath('chars/人物核对.html').replace('\\', '/')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 1000})
    pg.goto(url)
    pg.wait_for_timeout(1200)
    pg.locator('#NOCLUSTER_玄离').scroll_into_view_if_needed()
    pg.wait_for_timeout(900)
    loaded = pg.evaluate("""() => {
        const c = document.getElementById('NOCLUSTER_玄离');
        const im = [...c.querySelectorAll('.thumb img')];
        return [im.length, im.filter(i => i.naturalWidth > 0).length];
    }""")
    print('玄离缩略图 %d，加载成功 %d' % tuple(loaded))
    pg.locator('#NOCLUSTER_玄离').screenshot(path='data/tmp/xuanli_card.png')
    b.close()

# 无簇改名 dry-run
test = {'version': 1, 'rename': {'NOCLUSTER_玄离': '玄离'}, 'desc': {}, 'exclude': {}}
open('chars/修正.json.test', 'w', encoding='utf-8').write(json.dumps(test, ensure_ascii=False))
r = subprocess.run(['C:\\Users\\curre\\.conda\\envs\\copaw\\python.exe',
                    'tools/util/apply_corrections.py', '--dry', '--file', 'chars/修正.json.test'],
                   capture_output=True, text=True)
print('--- 同名 dry-run（应无改动）---')
print(r.stdout.strip() or r.stderr.strip())
os.remove('chars/修正.json.test')
