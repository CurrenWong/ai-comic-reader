# -*- coding: utf-8 -*-
"""下载 deepghs 动漫头部检测 v2.0_s_yv11 的 onnx + labels。"""
import json
import os
import urllib.request

os.chdir(r'D:\Project\AI_comic_reader')
os.makedirs('models', exist_ok=True)

BASE = 'https://huggingface.co/deepghs/anime_head_detection/resolve/main/head_detect_v2.0_s_yv11/'
for fn in ('model.onnx', 'labels.json', 'threshold.json', 'model_type.json'):
    try:
        req = urllib.request.Request(BASE + fn, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=120).read()
        dst = os.path.join('models', 'head_v20s_' + fn.replace('.json', '.json'))
        open(dst, 'wb').write(data)
        print('OK %-16s %9d B' % (fn, len(data)))
        if fn.endswith('.json'):
            print('   ', data.decode('utf-8', 'ignore')[:200].replace('\n', ' '))
    except Exception as e:
        print('失败 %s: %s' % (fn, str(e)[:80]))
