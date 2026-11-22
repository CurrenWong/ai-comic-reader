# -*- coding: utf-8 -*-
import io
p = 'tools/auto_seed.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace(
    "        picks.append({'id': p['id'], 'seed': best, 'desc': p['rep_desc'],",
    "        picks.append({'id': p['id'], 'seed': best, 'desc': p['rep_desc'],"
    " 'score': round(scored[0][0], 2) if scored else -9,")

s = s.replace(
    "        d.text((x + 2, 34 + BH), '%d章/%d页' % (p['chapters'], p['pages']), fill=(90, 90, 90), font=f2)",
    "        d.text((x + 2, 34 + BH), '%d章/%d页' % (p['chapters'], p['pages']), fill=(90, 90, 90), font=f2)\n"
    "        if p.get('score', 0) < 2.5:\n"
    "            d.text((x + 2, BH - 16), '建议人工挑', fill=(200, 40, 30), font=f2)")

s = s.replace(
    "    for p in picks:\n        print('  %s ← %s' % (p['id'], p['seed']))",
    "    for p in picks:\n        print('  %s ← %s  score=%.2f%s' % (p['id'], p['seed'], p['score'],"
    " '  <-- 建议人工挑' if p['score'] < 2.5 else ''))")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
