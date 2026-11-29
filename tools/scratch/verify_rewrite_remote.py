# -*- coding: utf-8 -*-
"""验证远端状态：作者是否已统一、是否还有 bak 文件、文件数、CI 结果。"""
import json
import subprocess


def gh(*a):
    r = subprocess.run(['gh'] + list(a), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.stdout


REPO = 'CurrenWong/ai-comic-reader'

print('=== 远端作者（分页取全部提交的作者/提交者）===')
authors, emails, committers = set(), set(), set()
page = 1
while True:
    out = gh('api', 'repos/%s/commits?per_page=100&page=%d' % (REPO, page))
    try:
        data = json.loads(out)
    except Exception:
        print('  解析失败：%s' % out[:200])
        break
    if not data:
        break
    for c in data:
        a = c['commit']['author']
        cm = c['commit']['committer']
        authors.add(a['name'])
        emails.add(a['email'])
        committers.add(cm['name'])
    page += 1
    if page > 5:
        break
print('  作者名: %s' % sorted(authors))
print('  作者邮箱: %s' % sorted(emails))
print('  提交者名: %s' % sorted(committers))

print('\n=== 远端 grep 整棵树：bak / _trash 相关 ===')
out = gh('api', 'repos/%s/git/trees/main?recursive=1' % REPO)
tree = json.loads(out)['tree']
blobs = [t['path'] for t in tree if t['type'] == 'blob']
bad = [p for p in blobs if 'bak' in p.lower() or p.startswith('_trash/')]
print('  blob 总数: %d' % len(blobs))
print('  含 bak / _trash 的路径: %d 个 %s' % (len(bad), bad[:5]))

print('\n=== 远端提交数 ===')
out = gh('api', 'repos/%s/commits?per_page=1' % REPO)
print('  最新提交: %s' % json.loads(out)[0]['sha'][:12])

print('\n=== CI 最近运行 ===')
out = gh('run', 'list', '--limit', '4')
print('  ' + (out or '（无）').replace('\n', '\n  ')[:800])

print('\n=== 匿名可访问性 ===')
import urllib.request
for u in ['https://raw.githubusercontent.com/%s/main/README.md' % REPO,
          'https://github.com/%s' % REPO]:
    try:
        with urllib.request.urlopen(urllib.request.Request(
                u, headers={'User-Agent': 'curl/8'}), timeout=45) as r:
            print('  %3d  %s' % (r.status, u))
    except Exception as e:
        print('  ERR  %s (%s)' % (u, e))
