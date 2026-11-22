# -*- coding: utf-8 -*-
import cv2
import numpy as np

net = cv2.dnn.readNetFromONNX('models/yolov8n-face.onnx')
names = net.getUnconnectedOutLayersNames()
print('输出层:', names)
blob = np.zeros((1, 3, 640, 640), np.float32)
net.setInput(blob)
outs = net.forward(names)
for n, o in zip(names, outs):
    print(n, o.shape)
