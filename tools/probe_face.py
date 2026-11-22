# -*- coding: utf-8 -*-
"""探测：OpenCV 自带的人脸级联在这套画风上能不能用。"""
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pages = sys.argv[1:] or ['pages/v1/ch002-〇一清凝/p0002.jpg',
                         'pages/v1/ch002-〇一清凝/p0010.jpg',
                         'pages/v1/ch027-二六无限/p0001.jpg']

casc_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
print('cascade:', os.path.exists(casc_path))
casc = cv2.CascadeClassifier(casc_path)

for rel in pages:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print('missing', rel)
        continue
    im = cv2.imread(p)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    faces = casc.detectMultiScale(g, 1.08, 5, minSize=(24, 24))
    print('%-42s faces=%d' % (rel[-24:], len(faces)))
    for (x, y, w, h) in faces[:6]:
        cv2.rectangle(im, (x, y), (x + w, y + h), (0, 0, 255), 1)
    out = os.path.join(ROOT, 'data', 'tmp', 'face_' + os.path.basename(rel))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cv2.imwrite(out, im)
    print('   ->', out)
