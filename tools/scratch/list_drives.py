# -*- coding: utf-8 -*-
"""列出本机可用盘符（排查 Y: 是否存在）。"""
import os
import string

for L in string.ascii_uppercase:
    p = '%s:\\' % L
    try:
        if os.path.exists(p):
            free = None
            try:
                import shutil
                free = shutil.disk_usage(p).free / 1073741824
            except Exception:
                pass
            names = []
            try:
                names = os.listdir(p)[:12]
            except Exception:
                pass
            print('  %s 存在  剩余 %.1f GB  顶层: %s' % (p, free if free else -1, names))
    except Exception as e:
        print('  %s 异常 %s' % (p, e))
