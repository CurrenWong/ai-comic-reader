# -*- coding: utf-8 -*-
"""把嵌入模型对比结论写进 docs/FINDINGS.md。"""
import io
import os

os.chdir(r'D:\Project\AI_comic_reader')
P = 'docs/FINDINGS.md'
s = io.open(P, encoding='utf-8').read()

if '图像嵌入向量' not in s:
    s += """
## 图像嵌入向量方案：不占优（2026-11-23 实测）

用 HuggingFace 上的通用模型给 3387 张人头图做嵌入，比较「1-NN 是否同一人」：

| 模型 | 维度 | 玄离(24) | 清凝(60) | 老君(60) | 备注 |
|---|---|---|---|---|---|
| CLIP ViT-B/32 | 512 | 29% | 12% | 13% | 图文对齐模型，非人脸识别 |
| DINOv2-small | 384 | 25% | 13% | 25% | 实例级特征，非身份 |
| SigLIP-base | 768 | 29% | 17% | 12% | 细粒度更好，仍非人脸识别 |

（干净集＝人工逐张确认的样本；在带噪的全集上数字更高，是因为标签本身有误判。）

对照：**文本描述 + 规则**的老君页级精确率 43–62%，明显高于任何嵌入模型。

结论与原因：

1. 这三个模型都不是**人脸识别**模型。CLIP/SigLIP 训练目标是图文对齐，DINOv2 是实例区分，
   都不是「同一个角色」。
2. 我们的输入是线稿小头像（200px 级），这类模型响应的是线条密度/画风，不是身份。
3. 动漫专用识别模型（ArcFace-anime 等）确实存在，但当前网络到 GitHub 时通时不通，
   HF 上能拿到的动漫模型只有检测（`deepghs/anime_face_detection`），没有识别/嵌入。

可行的替代：**让已有的视觉模型输出固定字段的属性向量**（发色/瞳色/发饰/耳形/疤痕），
而不是用通用图像嵌入 —— 也就是把现在的「文本描述 + 规则」升级成
「结构化属性表 + 规则」，可解释、可复核、可增量修正。

环境备忘：transformers 导入会踩坏掉的 torchaudio，用 `tools/util/stub_torchaudio.py`
先打桩再导入（不动环境）。
"""
    io.open(P, 'w', encoding='utf-8').write(s)
    print('FINDINGS 已记录')
else:
    print('已存在')
