# -*- coding: utf-8 -*-
import re, zipfile, os
import xml.etree.ElementTree as ET
NS = {'opf': 'http://www.idpf.org/2007/opf', 'c': 'urn:oasis:names:tc:opendocument:xmlns:container'}
z = zipfile.ZipFile(r'D:\Project\AI_comic_reader\src\book.epub')
opf_path = ET.fromstring(z.read('META-INF/container.xml')).find('.//c:rootfile', NS).get('full-path')
opf = ET.fromstring(z.read(opf_path))
base = os.path.dirname(opf_path)
man = {it.get('id'): os.path.normpath(os.path.join(base, it.get('href'))).replace('\\', '/')
       for it in opf.find('opf:manifest', NS)}
spine = [man[r.get('idref')] for r in opf.find('opf:spine', NS)]
print('spine len', len(spine))
for html in spine[:6]:
    raw = z.read(html).decode('utf-8', 'ignore')
    h2 = re.search(r'<h2[^>]*>(.*?)</h2>', raw, re.S)
    h2 = re.sub(r'<[^>]+>', '', h2.group(1)).strip() if h2 else ''
    tt = re.search(r'<title>(.*?)</title>', raw, re.S)
    tt = tt.group(1).strip() if tt else ''
    n = len(re.findall(r'<img[^>]+src="([^"]+)"', raw))
    print('%-22s h2=%-18r title=%-18r imgs=%d' % (html, h2, tt, n))
# 找所有 h2 里带 蓝溪镇 的
for html in spine:
    if '蓝溪镇' not in z.read(html).decode('utf-8', 'ignore'):
        continue
    raw = z.read(html).decode('utf-8', 'ignore')
    h2 = re.search(r'<h2[^>]*>(.*?)</h2>', raw, re.S)
    txt = re.sub(r'<[^>]+>', '', h2.group(1)).strip() if h2 else ''
    n = len(re.findall(r'<img[^>]+src="([^"]+)"', raw))
    print('VOL?', html, repr(txt), 'imgs', n)
