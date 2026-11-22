# -*- coding: utf-8 -*-
"""视觉/文本模型调用封装（DashScope OpenAI 兼容端点）。

用法：
  python tools/pipeline/vlm.py --img pages/.../p0001.jpg --prompt "描述这一页"
  python tools/pipeline/vlm.py --selftest
环境：DASHSCOPE_API_KEY（不落盘、不打印）
可用视觉模型（本账号实测）：qwen3-vl-plus
"""
import argparse
import base64
import json
import os
import sys
import time

from openai import OpenAI

BASE = os.environ.get('VLM_BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
MODEL_VLM = os.environ.get('VLM_MODEL', 'qwen3-vl-plus')
MODEL_TXT = os.environ.get('TXT_MODEL', 'qwen-plus')

_client = None


def client():
    global _client
    if _client is None:
        key = os.environ.get('DASHSCOPE_API_KEY')
        if not key:
            raise SystemExit('缺少 DASHSCOPE_API_KEY')
        _client = OpenAI(api_key=key, base_url=BASE, timeout=180, max_retries=2)
    return _client


def b64(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode()


def mime(path):
    p = path.lower()
    if p.endswith('.png'):
        return 'image/png'
    if p.endswith('.webp'):
        return 'image/webp'
    return 'image/jpeg'


def _call(content, model, max_tokens, temperature, json_only):
    kwargs = {}
    if json_only:
        kwargs['response_format'] = {"type": "json_object"}
    t0 = time.time()
    r = client().chat.completions.create(
        model=model, messages=[{"role": "user", "content": content}],
        max_tokens=max_tokens, temperature=temperature, **kwargs)
    u = r.usage
    usage = {'prompt': getattr(u, 'prompt_tokens', None),
             'completion': getattr(u, 'completion_tokens', None),
             'sec': round(time.time() - t0, 2), 'model': model}
    return (r.choices[0].message.content or ''), usage


def ask_img(path, prompt, model=None, max_tokens=1200, temperature=0.1, json_only=False):
    content = [{"type": "image_url",
                "image_url": {"url": "data:%s;base64,%s" % (mime(path), b64(path))}},
               {"type": "text", "text": prompt}]
    return _call(content, model or MODEL_VLM, max_tokens, temperature, json_only)


def ask_imgs(paths, prompt, model=None, max_tokens=1200, temperature=0.1, json_only=False):
    """多图输入：顺序即提示词里的「第 1 张 / 第 2 张」。"""
    content = []
    for p in paths:
        content.append({"type": "image_url",
                        "image_url": {"url": "data:%s;base64,%s" % (mime(p), b64(p))}})
    content.append({"type": "text", "text": prompt})
    return _call(content, model or MODEL_VLM, max_tokens, temperature, json_only)


def ask_text(prompt, model=None, max_tokens=2000, temperature=0.2, json_only=False):
    content = [{"type": "text", "text": prompt}]
    return _call(content, model or MODEL_TXT, max_tokens, temperature, json_only)


def selftest():
    print('base', BASE, '| vlm', MODEL_VLM, '| txt', MODEL_TXT)
    t, u = ask_text('只回两个字：通了')
    print('text :', t.strip()[:40], u)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--img')
    ap.add_argument('--prompt', default='简要描述这张图里有什么。')
    ap.add_argument('--model')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        selftest()
    else:
        t, u = ask_img(a.img, a.prompt, a.model)
        print(t)
        print(json.dumps(u, ensure_ascii=False))
