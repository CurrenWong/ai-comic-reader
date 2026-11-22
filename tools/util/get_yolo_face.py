# -*- coding: utf-8 -*-
"""探测可用的 YOLO 动漫人脸 ONNX 模型源（只下载，不推理）。"""
import os
import urllib.request

os.chdir(r'D:\Project\AI_comic_reader')
os.makedirs('models', exist_ok=True)

CAND = [
    # DeepGHS 动漫人脸检测（yolov8 系）
    ('anime_face_v1.4_s.onnx',
     'https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.4_s.onnx'),
    ('anime_face_v1.4_n.onnx',
     'https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.4_n.onnx'),
    # hpc203: YOLOv8 face + landmarks, OpenCV DNN 可直接吃
    ('yolov8n-face.onnx',
     'https://github.com/hpc203/yolov8-face-landmarks-opencv-dnn/raw/main/weights/yolov8n-face.onnx'),
    ('yunet_hf.onnx',
     'https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.2_n.onnx'),
]

for name, url in CAND:
    dst = os.path.join('models', name)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=60).read()
        if len(data) > 50000:
            open(dst, 'wb').write(data)
            print('OK   %-24s %8d B  <- %s' % (name, len(data), url.split('/')[2]))
        else:
            print('小   %-24s %8d B（可能错误页）' % (name, len(data)))
    except Exception as e:
        print('失败 %-24s %s' % (name, str(e)[:70]))
