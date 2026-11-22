# -*- coding: utf-8 -*-
"""端到端验证：模拟页面上的改动 → 导出 → apply_corrections --dry。"""
import json
import os
import subprocess

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
url = 'file:///' + os.path.abspath('chars/人物核对.html').replace('\\', '/')

sample = {
    'desc': {'Q03': '测试：远景小人，黑发高髻'},
    'personDesc': {},
    'exclude': {'Q01': ['chars/heads/p0146_5_2.jpg']},
    'rename': {'Q03': '测试人物'},
}

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 1000})
    pg.goto(url)
    pg.evaluate("s => localStorage.setItem('chars-review-v1', JSON.stringify(s))",
                {k: (json.loads(json.dumps(sample))[k]) for k in sample})
    pg.reload()
    pg.wait_for_timeout(600)
    stat = pg.locator('#stat').inner_text()
    print('改动计数：', stat)
    pg.click('#exp')
    pg.wait_for_timeout(300)
    out = pg.input_value('#out')
    json.loads(out)
    open('chars/修正.json.test', 'w', encoding='utf-8').write(out)
    print('导出 JSON 有效，%d 字节' % len(out))
    b.close()

r = subprocess.run(['C:\\Users\\curre\\.conda\\envs\\copaw\\python.exe',
                    'tools/util/apply_corrections.py', '--dry',
                    '--file', 'chars/修正.json.test'],
                   capture_output=True, text=True)
print('--- apply --dry ---')
print(r.stdout.strip() or r.stderr.strip())
os.remove('chars/修正.json.test')
print('测试文件已删')
