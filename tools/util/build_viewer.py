# -*- coding: utf-8 -*-
"""生成 chars/人物核对.html —— 本地交互式核对页（单文件、无依赖、离线可用）。

数据来源（只读）：data/person_graph3.json、data/user_names.json、
data/final_persons.json、data/person_desc_edits.json（若有）

用法：
  python tools/util/build_viewer.py
然后双击 chars/人物核对.html
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

OUT = os.path.join('chars', '人物核对.html')


def load(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def main():
    graph = load('data/person_graph3.json', {'persons': []})
    names = load('data/user_names.json', {})
    final = {x['name']: x for x in load('data/final_persons.json', [])}
    edits = load('data/person_desc_edits.json', {})

    pid_to_name = {}
    for name, v in names.items():
        for p in v.get('pids', []):
            pid_to_name[p] = name

    persons = []
    for c in graph['persons']:
        pid = c['id']
        name = pid_to_name.get(pid, '')
        persons.append({
            'id': pid,
            'name': name,
            'hair': c.get('hair', ''),
            'style': c.get('style', ''),
            'desc': (edits.get('clusters', {}) or {}).get(pid)
                    or c.get('rep_desc', ''),
            'rep': c.get('rep', ''),
            'members': c.get('members', []),
            'pages': c.get('pages', []),
            'chapters': c.get('chapters', []),
        })

    payload = {
        'persons': persons,
        'bbox': load('data/head_bbox.json', {}),
        'names': {k: {'pids': v.get('pids', []),
                      'exclude': v.get('exclude', []),
                      'extra': v.get('extra_members', []),
                      'note': v.get('note', ''),
                      'desc': (edits.get('persons', {}) or {}).get(k, '')}
                  for k, v in names.items()},
        'final': {k: {'pages': v.get('pages', []), 'evidence': v.get('evidence', [])}
                  for k, v in final.items()},
        'built_at': os.popen('echo %DATE% %TIME%').read().strip(),
    }

    html = TEMPLATE.replace('__DATA__', json.dumps(payload, ensure_ascii=False))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, 'w', encoding='utf-8').write(html)
    print('生成 %s（%.1f KB，%d 个簇，%d 个已命名人物）' % (
        OUT, os.path.getsize(OUT) / 1024, len(persons), len(names)))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<title>人物核对</title>
<style>
:root{--bg:#f7f7f8;--card:#fff;--line:#e3e4e8;--ink:#1f2328;--dim:#6b7280;
      --accent:#2563eb;--warn:#dc2626;--ok:#16a34a;}
*{box-sizing:border-box}
body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
     background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid var(--line);
       padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header h1{font-size:15px;margin:0;font-weight:600}
input[type=search]{padding:6px 10px;border:1px solid var(--line);border-radius:6px;width:220px}
button{padding:6px 12px;border:1px solid var(--line);background:#fff;border-radius:6px;
       cursor:pointer;font-size:13px}
button:hover{border-color:#bbb}
button.primary{background:var(--accent);color:#fff;border-color:var(--accent)}
.badge{font-size:12px;color:var(--dim)}
main{display:flex;align-items:flex-start}
nav{width:230px;flex:0 0 230px;padding:10px;position:sticky;top:52px;max-height:calc(100vh - 52px);
    overflow:auto}
nav .sec{font-size:12px;color:var(--dim);margin:12px 4px 4px}
nav a{display:flex;justify-content:space-between;padding:5px 8px;border-radius:6px;
      color:var(--ink);text-decoration:none;font-size:13px}
nav a:hover{background:#eef2ff}
nav a.active{background:#e0e7ff;font-weight:600}
nav a span{color:var(--dim);font-size:12px}
#panel{flex:1;padding:10px 16px 80px;max-width:1100px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;
      padding:16px;margin-bottom:16px}
.card h2{margin:0 0 4px;font-size:17px}
.meta{color:var(--dim);font-size:12px;margin-bottom:10px}
.row{display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap}
.rep{width:170px;border-radius:8px;border:1px solid var(--line);background:#fafafa;
     object-fit:contain}
.repw{width:170px;height:220px;border-radius:8px;border:1px solid var(--line);
      overflow:hidden;background:#fafafa;flex:0 0 170px}
.repw img{width:100%;height:100%;object-fit:fill;display:block}
textarea{width:100%;min-height:58px;padding:8px;border:1px solid var(--line);
         border-radius:6px;font:13px/1.55 inherit;resize:vertical}
textarea:focus{outline:2px solid #bfdbfe;border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:8px;margin-top:10px}
.thumb{position:relative;border:1px solid var(--line);border-radius:6px;overflow:hidden;
       background:#fafafa;aspect-ratio:3/4}
.thumb img{width:100%;height:100%;object-fit:fill;display:block}
.thumb .x{position:absolute;top:2px;right:2px;background:rgba(220,38,38,.92);color:#fff;
          border:0;border-radius:4px;font-size:11px;padding:1px 5px;cursor:pointer;opacity:0;
          transition:.12s}
.thumb:hover .x{opacity:1}
.thumb.out{opacity:.35;filter:grayscale(1)}
.thumb.out::after{content:"已剔除";position:absolute;inset:auto 0 0 0;background:rgba(220,38,38,.85);
                  color:#fff;font-size:11px;text-align:center;padding:1px}
.thumb .tag{position:absolute;left:2px;top:2px;background:rgba(0,0,0,.6);color:#fff;
            font-size:10px;padding:0 4px;border-radius:3px}
.pill{display:inline-block;background:#f1f5f9;border-radius:999px;padding:1px 8px;
      font-size:12px;margin-right:6px}
.pill.ev{background:#dcfce7;color:#166534}
.dirty{color:var(--warn);font-weight:600}
dialog{border:0;border-radius:10px;padding:0;width:min(760px,92vw)}
dialog::backdrop{background:rgba(0,0,0,.45)}
.dlg-h{padding:12px 16px;border-bottom:1px solid var(--line);font-weight:600}
.dlg-b{padding:12px 16px}
.dlg-f{padding:12px 16px;border-top:1px solid var(--line);display:flex;gap:8px;justify-content:flex-end}
.hint{color:var(--dim);font-size:12px}
</style></head>
<body>
<header>
  <h1>人物核对</h1>
  <input type="search" id="q" placeholder="搜名字 / 簇号 / 描述词">
  <button id="fAll" class="primary">全部</button>
  <button id="fNamed">已命名</button>
  <button id="fUnnamed">未命名</button>
  <span class="badge" id="stat"></span>
  <span style="flex:1"></span>
  <button id="undo">撤销改动</button>
  <button id="exp" class="primary">导出修正</button>
</header>
<main>
  <nav id="nav"></nav>
  <div id="panel"></div>
</main>

<dialog id="dlg">
  <div class="dlg-h">导出修正</div>
  <div class="dlg-b">
    <p class="hint">把下面内容另存为 <code>chars/修正.json</code>，然后运行
      <code>python tools/util/apply_corrections.py</code>。</p>
    <textarea id="out" style="min-height:260px;font-family:ui-monospace,Consolas,monospace"></textarea>
  </div>
  <div class="dlg-f">
    <button id="dl">下载 JSON</button>
    <button id="close" class="primary">关闭</button>
  </div>
</dialog>

<script>
const DATA = __DATA__;
const KEY = 'chars-review-v1';
let state = JSON.parse(localStorage.getItem(KEY) || '{"desc":{},"personDesc":{},"exclude":{},"rename":{}}');
let filter = 'all', query = '';

const byName = {};
DATA.persons.forEach(p => { if (p.name) (byName[p.name] = byName[p.name] || []).push(p); });

function save() { localStorage.setItem(KEY, JSON.stringify(state)); renderStat(); }
function dirtyCount() {
  return Object.keys(state.desc).length + Object.keys(state.personDesc).length
       + Object.keys(state.exclude).length + Object.keys(state.rename).length;
}
function renderStat() {
  const d = dirtyCount();
  document.getElementById('stat').innerHTML = d
    ? '<span class="dirty">' + d + ' 处未导出改动</span>'
    : '无改动';
}
function descOf(p) { return state.desc[p.id] !== undefined ? state.desc[p.id] : p.desc; }
const PRE = {};
Object.values(DATA.names || {}).forEach(v => {
  (v.pids || []).forEach(pid => { PRE[pid] = (PRE[pid] || []).concat(v.exclude || []); });
});
function isOut(p, img) {
  return ((state.exclude[p.id] || []).indexOf(img) >= 0)
      || ((PRE[p.id] || []).indexOf(img) >= 0 && !(state.include && (state.include[p.id] || []).indexOf(img) >= 0));
}
function match(p) {
  if (filter === 'named' && !p.name) return false;
  if (filter === 'unnamed' && p.name) return false;
  if (!query) return true;
  const s = (p.name + ' ' + p.id + ' ' + descOf(p) + ' ' + p.hair + p.style).toLowerCase();
  return s.indexOf(query.toLowerCase()) >= 0;
}

function renderNav() {
  const named = DATA.persons.filter(p => p.name && match(p));
  const un = DATA.persons.filter(p => !p.name && match(p))
                          .sort((a, b) => b.pages.length - a.pages.length);
  let h = '';
  if (named.length) {
    h += '<div class="sec">已命名 ' + named.length + '</div>';
    named.forEach(p => {
      h += '<a href="#' + p.id + '" data-pid="' + p.id + '">' +
           (p.name || '') + ' <span>' + p.id + '</span></a>';
    });
  }
  if (un.length) {
    h += '<div class="sec">未命名 ' + un.length + '（按页数）</div>';
    un.slice(0, 60).forEach(p => {
      h += '<a href="#' + p.id + '" data-pid="' + p.id + '">' + p.id +
           ' <span>' + p.pages.length + ' 页</span></a>';
    });
  }
  document.getElementById('nav').innerHTML = h;
}

function render() {
  renderNav();
  const list = DATA.persons.filter(match);
  const named = list.filter(p => p.name);
  document.getElementById('panel').innerHTML = named.map(card).join('')
    || '<p class="hint" style="padding:20px">当前筛选下没有人物，切到「全部」试试。</p>';
  document.getElementById('panel').innerHTML +=
    '<p class="hint" style="padding:0 4px">未命名簇在左侧列表里点选后同样可以改描述、改名。</p>';
  renderStat();
  bind();
}

function trimAttr(img) {
  const b = (DATA.bbox || {})[img];
  if (!b) return '';
  const [x, y, w, h] = b;
  if (w >= 0.995 && h >= 0.995) return '';
  return 'style="transform:translate(-' + (x * 100).toFixed(1) + '%,-' +
         (y * 100).toFixed(1) + '%) scale(' + (1 / w).toFixed(2) + ',' +
         (1 / h).toFixed(2) + ');transform-origin:0 0"';
}

function card(p) {
  const members = p.members || [];
  const shown = members.slice(0, 60);
  const outN = (state.exclude[p.id] || []).length;
  const nameVal = state.rename[p.id] !== undefined ? state.rename[p.id] : p.name;
  return `<section class="card" id="${p.id}">
    <h2>${nameVal || p.id} <span class="pill">${p.id}</span>
      ${p.hair ? '<span class="pill">发色 ' + p.hair + '</span>' : ''}
      ${p.style ? '<span class="pill">发型 ' + p.style + '</span>' : ''}
      ${outN ? '<span class="pill" style="background:#fee2e2;color:#991b1b">已剔除 ' + outN + '</span>' : ''}
    </h2>
    <div class="meta">${p.pages.length} 页 · ${p.chapters.length} 章 ·
      ${members.length} 张头图${p.chapters.length ? ' · ' + p.chapters.slice(0, 6).join('、') : ''}</div>
    <div class="row">
      ${p.rep ? '<div class="repw"><img src="../' + p.rep + '" loading="lazy" alt="" ' + trimAttr(p.rep) + '></div>' : ''}
      <div style="flex:1;min-width:260px">
        <div class="hint">人物名（可直接改，留空=未命名）</div>
        <input data-rename="${p.id}" value="${nameVal || ''}"
               style="width:200px;padding:6px 8px;border:1px solid #e3e4e8;border-radius:6px;margin:4px 0 10px">
        <div class="hint">外观描述（改成你认可的说法）</div>
        <textarea data-desc="${p.id}">${descOf(p).replace(/</g, '&lt;')}</textarea>
      </div>
    </div>
    <div class="grid">${shown.map(img =>
      `<div class="thumb ${isOut(p, img) ? 'out' : ''}">
         <img src="../${img}" loading="lazy" alt="" ${trimAttr(img)}>
         <button class="x" data-out="${p.id}" data-img="${img}" title="不是此人">✕</button>
       </div>`).join('')}</div>
    ${members.length > 60 ? '<p class="hint">仅显示前 60 张（共 ' + members.length + ' 张）</p>' : ''}
  </section>`;
}

function bind() {
  document.querySelectorAll('textarea[data-desc]').forEach(t => {
    t.oninput = () => {
      const pid = t.dataset.desc;
      const p = DATA.persons.find(x => x.id === pid);
      if (t.value === p.desc) delete state.desc[pid]; else state.desc[pid] = t.value;
      save();
    };
  });
  document.querySelectorAll('input[data-rename]').forEach(inp => {
    inp.oninput = () => {
      const pid = inp.dataset.rename;
      const p = DATA.persons.find(x => x.id === pid);
      if ((inp.value || '') === (p.name || '')) delete state.rename[pid];
      else state.rename[pid] = inp.value.trim();
      save();
    };
  });
  document.querySelectorAll('button[data-out]').forEach(b => {
    b.onclick = () => {
      const pid = b.dataset.out, img = b.dataset.img;
      const arr = state.exclude[pid] || (state.exclude[pid] = []);
      const i = arr.indexOf(img);
      if (i >= 0) arr.splice(i, 1); else arr.push(img);
      if (!arr.length) delete state.exclude[pid];
      save(); render();
    };
  });
}

document.getElementById('q').oninput = e => { query = e.target.value; render(); };
['all', 'named', 'unnamed'].forEach((k, i) => {
  const id = ['fAll', 'fNamed', 'fUnnamed'][i];
  document.getElementById(id).onclick = () => {
    filter = k;
    ['fAll', 'fNamed', 'fUnnamed'].forEach(x =>
      document.getElementById(x).classList.toggle('primary', x === id));
    render();
  };
});
document.getElementById('undo').onclick = () => {
  if (!confirm('清空所有未导出的改动？')) return;
  state = {desc: {}, personDesc: {}, exclude: {}, rename: {}};
  save(); render();
};
document.getElementById('exp').onclick = () => {
  const payload = {version: 1, built_at: DATA.built_at,
                   desc: state.desc, rename: state.rename,
                   exclude: state.exclude, person_desc: state.personDesc};
  document.getElementById('out').value = JSON.stringify(payload, null, 2);
  document.getElementById('dlg').showModal();
};
document.getElementById('close').onclick = () => document.getElementById('dlg').close();
document.getElementById('dl').onclick = () => {
  const blob = new Blob([document.getElementById('out').value], {type: 'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = '修正.json'; a.click();
};
render();
</script>
</body></html>
"""

if __name__ == '__main__':
    main()
