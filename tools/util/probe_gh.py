# -*- coding: utf-8 -*-
"""查 AK391/anime-face 的 releases 资产，直接下权重。"""
import json
import os
import urllib.request

os.chdir(r'D:\Project\AI_comic_reader')
os.makedirs('models', exist_ok=True)

try:
    req = urllib.request.Request('https://api.github.com/repos/AK391/anime-face/releases',
                                 headers={'User-Agent': 'Mozilla/5.0'})
    rel = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    for r in rel:
        print('release', r['tag_name'])
        for a in r.get('assets', []):
            print('   %-34s %8d B  %s' % (a['name'], a['size'], a['browser_download_url']))
except Exception as e:
    print('API 失败', str(e)[:120])

# 顺便看看仓库里的模型文件
for u in ('https://api.github.com/repos/AK391/anime-face/git/trees/main?recursive=1',):
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        t = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        for e in t.get('tree', []):
            if e['path'].endswith(('.pt', '.pth', '.onnx', '.pkl')):
                print('  repo 资产: %-40s %8d' % (e['path'], e.get('size', 0)))
    except Exception as e:
        print('tree 失败', str(e)[:120])
