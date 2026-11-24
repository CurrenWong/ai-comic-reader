# -*- coding: utf-8 -*-
"""给 add_character.py 加 --seed-file（从文件读逗号分隔的种子清单）。"""
import io

p = r'D:\Project\AI_comic_reader\tools\util\add_character.py'
s = io.open(p, encoding='utf-8').read()
old = """ap.add_argument('--n', type=int, default=12)"""
new = """ap.add_argument('--n', type=int, default=12)
ap.add_argument('--seed-file', default='')"""
assert old in s
s = s.replace(old, new, 1)
old2 = """if a.from_mode:
    modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
    files = modes[a.from_mode - 1]['files'][:a.n]
else:"""
new2 = """if a.seed_file:
    files = [x.strip() for x in io.open(a.seed_file, encoding='utf-8').read().split(',')
             if x.strip()]
elif a.from_mode:
    modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
    files = modes[a.from_mode - 1]['files'][:a.n]
else:"""
assert old2 in s
s = s.replace(old2, new2, 1)
io.open(p, 'w', encoding='utf-8').write(s)
print('add_character.py 已支持 --seed-file')
