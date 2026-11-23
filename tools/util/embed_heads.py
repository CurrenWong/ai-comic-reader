# -*- coding: utf-8 -*-
"""用 CLIP 给全部人头图做图像嵌入，缓存到 data/tmp/emb_<model>.npy。

用法：
  python tools/util/embed_heads.py --model openai/clip-vit-base-patch32
"""
import argparse
import io
import json
import os
import sys
import time

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'util'))
import stub_torchaudio  # noqa: F401,E402

import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402
from transformers import CLIPModel, CLIPProcessor  # noqa: E402


def head_files():
    fs, seen = [], set()
    for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            if h['file'] in seen or not os.path.exists(h['file']):
                continue
            seen.add(h['file'])
            fs.append(h['file'])
    return fs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='openai/clip-vit-base-patch32')
    ap.add_argument('--batch', type=int, default=32)
    a = ap.parse_args()

    tag = a.model.split('/')[-1].replace('-', '')
    out_npy = 'data/tmp/emb_%s.npy' % tag
    out_meta = 'data/tmp/emb_%s.json' % tag
    if os.path.exists(out_npy):
        print('已存在', out_npy)
        return

    files = head_files()
    print('待嵌入 %d 张，加载模型 %s ...' % (len(files), a.model), flush=True)
    t0 = time.time()
    model = CLIPModel.from_pretrained(a.model)
    proc = CLIPProcessor.from_pretrained(a.model)
    model.eval()
    print('模型就绪 %.0f 秒' % (time.time() - t0), flush=True)

    embs = []
    with torch.no_grad():
        for i in range(0, len(files), a.batch):
            batch = files[i:i + a.batch]
            imgs = [Image.open(f).convert('RGB') for f in batch]
            inp = proc(images=imgs, return_tensors='pt')
            vout = model.vision_model(pixel_values=inp['pixel_values'])
            pooled = vout.pooler_output if hasattr(vout, 'pooler_output') else vout[1]
            v = model.visual_projection(pooled)
            v = v / v.norm(dim=-1, keepdim=True)
            embs.append(v.numpy().astype('float32'))
            if (i // a.batch) % 20 == 0:
                el = time.time() - t0
                print('  %d/%d  %.0f 秒' % (i + len(batch), len(files), el), flush=True)
    arr = np.vstack(embs)
    np.save(out_npy, arr)
    json.dump(files, open(out_meta, 'w', encoding='utf-8'), ensure_ascii=False)
    print('写出 %s  形状 %s  总耗时 %.1f 分钟' % (out_npy, arr.shape, (time.time() - t0) / 60))


if __name__ == '__main__':
    main()
