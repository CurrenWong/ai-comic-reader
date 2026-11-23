# -*- coding: utf-8 -*-
"""用不同嵌入模型给头图做向量，并直接评测 1-NN 身份准确率。

支持：facebook/dinov2-small、google/siglip-base-patch16-224、openai/clip-vit-base-patch32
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


def build(model_name):
    if 'dinov2' in model_name:
        from transformers import AutoImageProcessor, AutoModel
        proc = AutoImageProcessor.from_pretrained(model_name)
        model = AutoModel.from_pretrained(model_name)
        kind = 'dino'
    elif 'siglip' in model_name:
        from transformers import AutoProcessor, SiglipModel
        proc = AutoProcessor.from_pretrained(model_name)
        model = SiglipModel.from_pretrained(model_name)
        kind = 'siglip'
    else:
        from transformers import CLIPModel, CLIPProcessor
        proc = CLIPProcessor.from_pretrained(model_name)
        model = CLIPModel.from_pretrained(model_name)
        kind = 'clip'
    model.eval()
    return model, proc, kind


def embed_batch(model, proc, kind, imgs):
    inp = proc(images=imgs, return_tensors='pt')
    with torch.no_grad():
        if kind == 'dino':
            v = model(**inp).last_hidden_state[:, 0]        # CLS
        elif kind == 'siglip':
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        else:
            vout = model.vision_model(pixel_values=inp['pixel_values'])
            pooled = vout.pooler_output if hasattr(vout, 'pooler_output') else vout[1]
            v = model.visual_projection(pooled)
    v = v / v.norm(dim=-1, keepdim=True)
    return v.numpy().astype('float32')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--batch', type=int, default=16)
    a = ap.parse_args()

    tag = a.model.split('/')[-1].replace('-', '')
    npy = 'data/tmp/emb_%s.npy' % tag
    files = head_files()
    if not os.path.exists(npy):
        print('加载 %s ...' % a.model, flush=True)
        model, proc, kind = build(a.model)
        print('模型就绪', flush=True)
        t0 = time.time()
        out = []
        for i in range(0, len(files), a.batch):
            imgs = [Image.open(f).convert('RGB') for f in files[i:i + a.batch]]
            out.append(embed_batch(model, proc, kind, imgs))
            if (i // a.batch) % 40 == 0:
                print('  %d/%d %.0f 秒' % (i, len(files), time.time() - t0), flush=True)
        arr = np.vstack(out)
        np.save(npy, arr)
        json.dump(files, open('data/tmp/emb_%s.json' % tag, 'w', encoding='utf-8'),
                  ensure_ascii=False)
        print('嵌入完成 %s %s，用时 %.1f 分钟' % (npy, arr.shape, (time.time() - t0) / 60))
    else:
        arr = np.load(npy)
        print('复用已有', npy, arr.shape)

    # ---- 1-NN 评测 ----
    meta = 'data/tmp/emb_%s.json' % tag
    if not os.path.exists(meta):
        json.dump(files, open(meta, 'w', encoding='utf-8'), ensure_ascii=False)
    files = json.load(open(meta, encoding='utf-8'))
    idx = {f: i for i, f in enumerate(files)}
    pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

    S = arr @ arr.T
    np.fill_diagonal(S, -2.0)
    nn = S.argmax(axis=1)
    print('\n=== %s：1-NN 身份准确率 ===' % tag)
    for person, fs in pf.items():
        if len(fs) < 5:
            continue
        ids = [idx[f] for f in fs if f in idx]
        if not ids:
            continue
        hit = sum(1 for i in ids if files[nn[i]] in set(fs))
        print('  %-4s %3d 张 → %.0f%%' % (person, len(ids), 100.0 * hit / len(ids)))


if __name__ == '__main__':
    main()
