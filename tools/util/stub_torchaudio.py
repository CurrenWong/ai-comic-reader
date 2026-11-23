# -*- coding: utf-8 -*-
"""在导入 transformers 前把坏掉的 torchaudio 替换成桩模块。

坏因：torchaudio 的二进制与 torch 2.8 不匹配（WinError 127），
而 transformers 在 import 时会加载 torchaudio。
本模块只提供占位，不改动环境。
"""
import importlib.machinery
import sys
import types


class _Any:
    def __init__(self, *a, **k):
        pass

    def __getattr__(self, k):
        if k.startswith('__') and k.endswith('__'):
            raise AttributeError(k)
        return _Any()

    def __call__(self, *a, **k):
        return _Any()

    def __iter__(self):
        return iter(())


def install_stub():
    if 'torchaudio' in sys.modules:
        return
    m = types.ModuleType('torchaudio')
    m.__file__ = os.path.join(os.path.dirname(__file__), '_torchaudio_stub.py')
    m.__version__ = '0.0.0-stub'
    m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
    m.__loader__ = None
    m.__path__ = []

    def _getattr(name):
        if name.startswith('__') and name.endswith('__'):
            raise AttributeError(name)
        return _Any()

    m.__getattr__ = _getattr
    sys.modules['torchaudio'] = m


import os  # noqa: E402
install_stub()
