# -*- coding: utf-8 -*-
"""把 git 里的旧模板取回，套上新的「未命名可见 + 缩略图」改动，拼回 build_viewer.py。"""
import io
import re

old = io.open('data/tmp/bv_head.py', encoding='utf-8').read()
i = old.find('TEMPLATE = r"""')
tpl = old[i:]
tail = old[old.find('if __name__'):]
tpl = tpl[:tpl.find('if __name__')].rstrip() + '\n'

# 1) 状态：加 selected
tpl = tpl.replace("let filter = 'all', query = '';", "let filter = 'all', query = '', selected = null;")

# 2) render：支持选中单簇 + 未命名卡片
old_render = re.search(r"function render\(\) \{.*?\n\}\n", tpl, re.S).group(0)
new_render = """function render() {
  renderNav();
  const panel = document.getElementById('panel');
  if (selected) {
    const p = DATA.persons.find(x => x.id === selected);
    panel.innerHTML = '<p class="hint" style="padding:0 4px 10px">' +
      '<a href="#" id="back">← 返回列表</a></p>' + (p ? card(p, 200) : '找不到该簇');
    const back = document.getElementById('back');
    if (back) back.onclick = e => { e.preventDefault(); selected = null; render(); };
  } else {
    const list = DATA.persons.filter(match);
    let html = '';
    if (filter !== 'unnamed') {
      html += list.filter(p => p.name).map(p => card(p, 60)).join('');
    }
    if (filter !== 'named') {
      const un = list.filter(p => !p.name)
                     .sort((a, b) => b.pages.length - a.pages.length).slice(0, 40);
      if (un.length) {
        html += '<h3 style="font-size:14px;color:#6b7280;margin:20px 4px 8px">' +
                '未命名簇 ' + un.length + ' 个（点左侧可单独查看/改名/改描述）</h3>' +
                un.map(p => card(p, 30)).join('');
      }
    }
    panel.innerHTML = html ||
      '<p class="hint" style="padding:20px">当前筛选下没有内容，切到「全部」试试。</p>';
  }
  renderStat();
  bind();
  document.querySelectorAll('nav a[data-pid]').forEach(a => {
    a.classList.toggle('active', a.dataset.pid === selected);
    a.onclick = e => {
      e.preventDefault();
      selected = a.dataset.pid;
      render();
      window.scrollTo(0, 0);
    };
  });
}
"""
tpl = tpl.replace(old_render, new_render)

# 3) 导航列出全部未命名（不只 60 个）
tpl = tpl.replace("    un.slice(0, 60).forEach(p => {", "    un.forEach(p => {")

# 4) card 支持 maxN
tpl = tpl.replace("function card(p) {", "function card(p, maxN) {")
tpl = tpl.replace("const shown = members.slice(0, 60);", "const shown = members.slice(0, maxN || 60);")
tpl = tpl.replace("""    ${members.length > 60 ? '<p class="hint">仅显示前 60 张（共 ' + members.length + ' 张）</p>' : ''}""",
                  """    ${members.length > (maxN || 60) ? '<p class="hint">仅显示前 ' + (maxN || 60) + ' 张（共 ' + members.length + ' 张）</p>' : ''}""")

# 5) 图片不再用 ../，缩略图已在 chars/temp/thumbs 下
tpl = tpl.replace('<div class="repw"><img src="../\' + p.rep', '<div class="repw"><img src="\' + p.rep')
tpl = tpl.replace("""'<div class="repw"><img src="../' + p.rep + '" loading="lazy" alt="" ' + trimAttr(p.rep) + '></div>'""",
                  """'<div class="repw"><img src="' + p.rep + '" loading="lazy" alt=""></div>'""")
tpl = tpl.replace("""         <img src="../${img}" loading="lazy" alt="" ${trimAttr(img)}>""",
                  """         <img src="${img}" loading="lazy" alt="">""")

head = io.open('tools/util/build_viewer.py', encoding='utf-8').read()
if 'if __name__' in head:
    head = head[:head.find('if __name__')].rstrip() + '\n\n\n'
out = head + tpl + '\n\n' + tail
io.open('tools/util/build_viewer.py', 'w', encoding='utf-8').write(out)
print('拼回完成，%d 字节；检查：' % len(out),
      'selected' in out, 'function card(p, maxN)' in out,
      'src="../' not in out, 'TEMPLATE' in out, 'if __name__' in out)
