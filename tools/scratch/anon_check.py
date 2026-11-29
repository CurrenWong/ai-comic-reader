# -*- coding: utf-8 -*-
"""匿名（不带任何凭证）访问性验证：raw README + 仓库页 + 动态徽章不必要。"""
import urllib.error
import urllib.request

TARGETS = [
    'https://raw.githubusercontent.com/CurrenWong/ai-comic-reader/main/README.md',
    'https://raw.githubusercontent.com/CurrenWong/ai-comic-reader/main/LICENSE',
    'https://raw.githubusercontent.com/CurrenWong/ai-comic-reader/main/docs/img/pipeline.svg',
    'https://github.com/CurrenWong/ai-comic-reader',
    'https://github.com/CurrenWong/ai-comic-reader/actions',
]
for u in TARGETS:
    req = urllib.request.Request(u, headers={'User-Agent': 'curl/8'})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            body = r.read()
            extra = ''
            if u.endswith('README.md'):
                first = body.decode('utf-8', 'replace').splitlines()[0]
                extra = '  ← %s' % first
            print('  %3s  %8d B  %s%s' % (r.status, len(body), u.split('/')[-1] or u, extra))
    except urllib.error.HTTPError as e:
        print('  %3s  %-8s %s' % (e.code, '-', u))
    except Exception as e:
        print('  ERR  %-8s %s (%s)' % ('-', u, e))
