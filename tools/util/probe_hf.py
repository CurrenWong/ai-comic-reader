# -*- coding: utf-8 -*-
"""查 HF 上 deepghs 系动漫人脸检测模型的文件名。"""
import json
import urllib.request

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')

for repo in ('deepghs/anime_face_detection', 'deepghs/anime_head_detection',
             'deepghs/imgutils-models'):
    try:
        d = json.loads(get('https://huggingface.co/api/models/%s' % repo))
        files = [s['rfilename'] for s in d.get('siblings', [])]
        print(repo, '->', len(files), 'files')
        for f in files[:20]:
            print('   ', f)
    except Exception as e:
        print(repo, '失败', str(e)[:80])
