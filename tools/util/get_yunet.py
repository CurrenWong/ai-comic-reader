# -*- coding: utf-8 -*-
"""下载 YuNet 人脸模型（cv2.FaceDetectorYN 用）。"""
import urllib.request

URLS = [
    'https://raw.githubusercontent.com/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx',
    'https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx',
]
for u in URLS:
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=30).read()
        if len(data) > 100000:
            open(r'D:\Project\AI_comic_reader\models\yunet.onnx', 'wb').write(data)
            print('下载成功 %d 字节 <- %s' % (len(data), u))
            break
        print('太小(%d)，跳过 %s' % (len(data), u))
    except Exception as e:
        print('失败 %s: %s' % (u[:60], e))
