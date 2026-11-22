# -*- coding: utf-8 -*-
"""重定位后统一修正：ROOT 层级、sys.path 引导、import sys、文档里的路径示例。"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
TOOLS = os.path.join(ROOT, 'tools')

OLD_ROOT = re.compile(
    r"^(ROOT|ROOT_DIR)\s*=\s*os\.path\.dirname\(os\.path\.dirname\(os\.path\.abspath\(__file__\)\)\)",
    re.M)
NEW_ROOT = r"\1 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))"

PATH_LINES = re.compile(r"^sys\.path\.insert\(.*\)\n?", re.M)


def fix(path):
    src = open(path, encoding='utf-8').read()
    orig = src

    src = OLD_ROOT.sub(NEW_ROOT, src)
    src = PATH_LINES.sub('', src)

    if 'import sys' not in src:
        lines = src.split('\n')
        for i, l in enumerate(lines):
            if l.startswith('import ') and 'sys' not in l:
                lines.insert(i, 'import sys')
                break
        src = '\n'.join(lines)

    # 引导必须放在 ROOT 定义之后
    m = re.search(r"^(ROOT|ROOT_DIR)\s*=.*$", src, re.M)
    if m:
        boot = ["", "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))",
                "sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))"]
        src = src[:m.end()] + '\n'.join(boot) + src[m.end():]

    if src != orig:
        open(path, 'w', encoding='utf-8').write(src)
        return True
    return False


def fix_docs():
    n = 0
    for base, dirs, files in os.walk(TOOLS):
        if 'scratch' in base:
            continue
        for fn in files:
            if not fn.endswith('.py'):
                continue
            p = os.path.join(base, fn)
            s = open(p, encoding='utf-8').read()
            o = s
            s = re.sub(r"tools/(\d\d_[a-z_]+\.py)", lambda m: 'tools/pipeline/' + m.group(1), s)
            s = re.sub(r"tools/([a-z_]+\.py)",
                       lambda m: ('tools/pipeline/' if os.path.exists(
                           os.path.join(TOOLS, 'pipeline', m.group(1)))
                           else 'tools/util/') + m.group(1), s)
            if s != o:
                open(p, 'w', encoding='utf-8').write(s)
                n += 1
    return n


def main():
    n = 0
    for d in ('pipeline', 'util'):
        base = os.path.join(TOOLS, d)
        if not os.path.isdir(base):
            continue
        for fn in sorted(os.listdir(base)):
            if fn.endswith('.py') and fix(os.path.join(base, fn)):
                n += 1
    print('修正 %d 个脚本' % n)
    print('文档路径修正 %d 个' % fix_docs())


if __name__ == '__main__':
    main()
