# -*- coding: utf-8 -*-
"""逐个上传交付文件到 tmpfile.link（该服务只收 jpg/png/md 等安全类型），校验每个链接，
   并生成一份链接清单再上传。"""
import io
import json
import os
import shutil
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
SRC = 'data/tmp/interp5c'
WORK = 'data/tmp/tf_upload'
os.makedirs(WORK, exist_ok=True)
PAGES = ['0048', '0236', '0718', '0875', '0957']
ITEMS = []
for pg in PAGES:
    ITEMS.append((os.path.join(SRC, 'p%s_解读框版v2.jpg' % pg), 'page%s_v2_boxed.jpg' % pg))
for pg in PAGES:
    ITEMS.append((os.path.join(SRC, 'p%s_p与h对照.jpg' % pg), 'page%s_ph_compare.jpg' % pg))
ITEMS.append((os.path.join(SRC, 'p0957_下半_放大.jpg'), 'page0957_closeup.jpg'))
ITEMS.append(('docs/png/五页解读流程测试_完整重跑.png', 'interp_report.png'))
ITEMS.append(('docs/png/解读流水线.png', 'interp_pipeline_doc.png'))
ITEMS.append(('docs/解读流水线.md', 'interp_pipeline.md'))
ITEMS.append((os.path.join(SRC, '五页解读_口径A全套.zip'), 'ai_comic_interp_5pages.zip'))


def upload(path):
    r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % path,
                        'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    t = (r.stdout or '').strip()
    try:
        return json.loads(t)
    except Exception:
        return {'raw': t[:200]}


def verify(url, expect):
    r = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}', '-L', url],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '').strip().split()
    return (out[0] == '200' and len(out) > 1 and int(out[1]) == expect), out


lines = ['# 交付文件链接（tmpfile.link 匿名上传，7 天后自动删除）', '',
         '说明：tmpfile.link 当前**拒收压缩包/二进制**（zip/tar/gz 均报 Failed to store），',
         '所以 13 个文件是逐个上传的；zip 原文在 Y:\\copawdata\\五页解读_口径A全套.zip 可本地取。', '',
         '| 文件 | 大小 | 链接 | 校验 |', '|---|---|---|---|']
links = []
for src, name in ITEMS:
    if not os.path.exists(src):
        lines.append('| `%s` | — | **缺失** | — |' % name)
        continue
    if name.endswith('.zip'):
        lines.append('| `%s` | %.1f MB | 暂不支持（该站拒收压缩包，文件见 Y:\\copawdata） | — |'
                     % (name, os.path.getsize(src) / 1048576))
        continue
    w = os.path.join(WORK, name)
    shutil.copy2(src, w)
    d = upload(w)
    link = d.get('downloadLink') or ''
    if not link:
        lines.append('| `%s` | %.1f MB | **上传失败**：%s | — |'
                     % (name, os.path.getsize(src) / 1048576, (d.get('raw') or '')[:80]))
        continue
    ok, chk = verify(link, os.path.getsize(src))
    lines.append('| `%s` | %.1f MB | %s | %s |' % (name, os.path.getsize(src) / 1048576,
                                                  link, 'HTTP %s %s 字节' % (chk[0], chk[1])))
    links.append((name, link))
    print('[OK] %-26s %s' % (name, link))

lp = os.path.join(WORK, 'links.md')
io.open(lp, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
d = upload(lp)
link = d.get('downloadLink')
if link:
    ok, chk = verify(link, os.path.getsize(lp))
    print('\n[清单] %s  （校验 %s %s）' % (link, chk[0], chk[1]))
else:
    print('\n[清单] 上传失败: %s' % (d.get('raw') or '')[:200])
print('成功上传 %d 个文件' % len(links))
