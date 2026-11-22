# -*- coding: utf-8 -*-
"""探测当前账号可用的视觉模型。"""
import os, sys, json
from openai import OpenAI
from PIL import Image
import io, base64

key = os.environ['DASHSCOPE_API_KEY']
cli = OpenAI(api_key=key, base_url='https://dashscope.aliyuncs.com/compatible-mode/v1',
             timeout=60, max_retries=0)

# 极小测试图（120x120 纯色块 + 一个黑点）
im = Image.new('RGB', (120, 120), (250, 250, 250))
for x in range(50, 70):
    for y in range(50, 70):
        im.putpixel((x, y), (0, 0, 0))
buf = io.BytesIO(); im.save(buf, format='JPEG', quality=80)
b64 = base64.b64encode(buf.getvalue()).decode()

CAND = ['qwen-vl-max-latest', 'qwen-vl-max', 'qwen-vl-plus', 'qwen-vl-plus-latest',
        'qwen2.5-vl-72b-instruct', 'qwen2.5-vl-32b-instruct', 'qwen2.5-vl-7b-instruct',
        'qwen3-vl-plus', 'qwen3-vl-max', 'qwen3-vl-235b-a22b-instruct',
        'qwen3-vl-30b-a3b-instruct', 'qwen3-vl-flash', 'qvq-max']

for m in CAND:
    try:
        r = cli.chat.completions.create(
            model=m, max_tokens=8, temperature=0,
            messages=[{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
                {"type": "text", "text": "这张图中间是什么颜色？只答颜色。"}]}])
        print('OK  ', m, '->', (r.choices[0].message.content or '').strip()[:20])
    except Exception as e:
        msg = str(e)
        code = msg.split("'code': '")[-1].split("'")[0] if "'code': '" in msg else msg[:60]
        print('FAIL', m, '|', code)
