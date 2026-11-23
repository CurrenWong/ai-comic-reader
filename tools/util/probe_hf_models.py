# -*- coding: utf-8 -*-
"""在 HuggingFace 上找动漫人脸识别/嵌入模型。"""
import json
import urllib.request

def api(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())

for q in ('anime face recognition', 'anime character embedding', 'anime_face',
          'arcface anime'):
    try:
        d = api('https://huggingface.co/api/models?search=%s&limit=12&sort=downloads'
                % urllib.parse.quote(q))
        print('\n== 搜索：%s' % q)
        for m in d:
            print('   %-52s 下载 %s' % (m['modelId'], m.get('downloads', '?')))
    except Exception as e:
        print(q, '失败', str(e)[:80])
