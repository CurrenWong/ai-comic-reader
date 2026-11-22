# -*- coding: utf-8 -*-
import sys
import collections
import os

ls = [l.strip() for l in open('data/tmp/tracked.txt', encoding='utf-8') if l.strip()]
print('tracked files:', len(ls))
c = collections.Counter(l.split('/')[0] for l in ls)
print(dict(c))
big = [l for l in ls if l.endswith(('.jpg', '.png', '.jpeg'))]
print('tracked images:', len(big), big[:5])
tot = sum(os.path.getsize(l) for l in ls if os.path.exists(l))
print('tracked bytes: %.1f MB' % (tot / 1048576))
byext = collections.Counter(os.path.splitext(l)[1] for l in ls)
print(dict(byext))
