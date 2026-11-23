# -*- coding: utf-8 -*-
"""md → 带样式的 HTML → 整页 PNG（系统 Edge/Chrome 无头截图）。

输出到 md 同级的 png/ 子目录（**不放在报告旁边，避免与图表版 PNG 撞名**）：
    chars/头图聚类/清单.md  →  chars/头图聚类/png/清单.png

用法：
    python tools/util/md2png.py 文件.md [...]     # 指定文件
    python tools/util/md2png.py --all             # chars/ 与 chars/头图聚类/ 下全部报告
"""
import io
import os
import sys

import markdown

os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

BROWSERS = [r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']

CSS = """
* { box-sizing: border-box; }
body { margin:0; padding:30px 34px 38px; background:#fff; color:#1c1c1e;
       font-family:'Microsoft YaHei','Segoe UI',sans-serif; font-size:15px;
       line-height:1.7; max-width:1180px; }
h1 { font-size:26px; margin:0 0 16px; padding-bottom:9px;
     border-bottom:3px solid #2c5f9e; color:#17324f; }
h2 { font-size:19.5px; margin:26px 0 10px; padding-left:10px;
     border-left:5px solid #2c5f9e; color:#17324f; }
h3 { font-size:16.5px; margin:20px 0 9px; color:#26476b; }
table { border-collapse:collapse; margin:12px 0 18px; width:100%; font-size:13px; }
th, td { border:1px solid #cdd7e3; padding:6px 9px; text-align:left;
         vertical-align:top; }
th { background:#eaf1f9; font-weight:600; color:#17324f; }
tr:nth-child(even) td { background:#fafcfe; }
code { background:#f1f3f6; padding:1.5px 5px; border-radius:4px;
       font-family:Consolas,monospace; font-size:12.5px; color:#a3325c; }
pre { background:#f6f8fa; border:1px solid #e3e8ee; border-radius:7px;
      padding:11px 13px; overflow-x:auto; }
pre code { background:none; color:#22303f; font-size:12px; }
blockquote { margin:12px 0; padding:9px 15px; background:#fff9e8;
             border-left:4px solid #e5b34a; color:#5c4a1a; }
ul, ol { padding-left:24px; }
li { margin:3px 0; }
strong { color:#0f2d4d; }
hr { border:none; border-top:1px solid #dfe6ee; margin:22px 0; }
.foot { margin-top:28px; padding-top:10px; border-top:1px solid #e3e8ee;
        color:#94a3b4; font-size:11px; }
"""


def to_html(md_text, title):
    body = markdown.markdown(md_text, extensions=['tables', 'fenced_code',
                                                  'sane_lists'])
    return ('<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8">'
            '<title>%s</title><style>%s</style></head><body>%s'
            '<div class="foot">AI_comic_reader · %s</div></body></html>'
            % (title, CSS, body, title))


def render(md_path, scale=1.5, max_css_h=7400):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    md_text = io.open(md_path, encoding='utf-8').read()
    title = os.path.splitext(os.path.basename(md_path))[0]
    outdir = os.path.join(os.path.dirname(md_path) or '.', 'png')
    os.makedirs(outdir, exist_ok=True)
    isnap = os.path.join(outdir, title + '.snap.html')
    base = os.path.join(outdir, title)
    io.open(isnap, 'w', encoding='utf-8').write(to_html(md_text, title))
    exe = next((b for b in BROWSERS if os.path.exists(b)), None)
    parts = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        page = b.new_page(viewport={'width': 1260, 'height': 1200},
                          device_scale_factor=scale)
        page.goto('file:///' + os.path.abspath(isnap).replace('\\', '/'))
        page.wait_for_timeout(400)
        total = int(page.evaluate('document.body.scrollHeight'))
        if total <= max_css_h:
            p = base + '.png'
            page.screenshot(path=p, full_page=True)
            parts = [p]
        else:
            h = 7000
            n = (total + h - 1) // h
            for i in range(n):
                p = '%s_p%d.png' % (base, i + 1)
                page.screenshot(path=p, full_page=True,
                                clip={'x': 0, 'y': i * h, 'width': 1260,
                                      'height': min(h, total - i * h)})
                parts.append(p)
        b.close()
    os.remove(isnap)
    for p in parts:
        im = Image.open(p).convert('RGB')
        im.quantize(colors=128, method=Image.MEDIANCUT).save(p, optimize=True)
        print('-> %s  %s  (%.0f KB)' % (p, im.size, os.path.getsize(p) / 1024))


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        args = ['--all']
    if args[0] == '--all':
        args = []
        for d in ['chars', 'chars/头图聚类']:
            if os.path.isdir(d):
                args += [os.path.join(d, f) for f in sorted(os.listdir(d))
                         if f.endswith('.md') and not f.startswith(('README', 'AGENTS'))]
    for a in args:
        if a.endswith('.md') and os.path.exists(a):
            render(a)
