# -*- coding: utf-8 -*-
"""生成 chars/真值表v2核对.html：候选归属，人工确认/改判。

两种视图：
  · 按人 —— 每人一段，便于整批过
  · 按页 —— 同一页的所有候选头图并排，一眼看出这页都有谁（默认，更快）

键盘：←/→ 选卡，1清凝 2老君 3无限 4玄离 0置空，Enter 下一个未定的
导出：{"assign": {文件: 人物}, "reject": [文件, ...]}
应用：python tools/util/apply_truth_v2.py --file chars/真值表v2确认.json
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

SRC = sys.argv[1] if len(sys.argv) > 1 else 'data/truth_v2.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'chars/真值表v2核对.html'
D = json.load(open(SRC, encoding='utf-8'))
assign = D['assign']
seeds = D['seeds']
PEOPLE = ['清凝', '老君', '无限', '玄离']

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

items = []
for f, (p, sc, mg, bucket) in assign.items():
    if bucket == '未命名':
        continue
    items.append({'file': f, 'person': p, 'score': sc, 'margin': mg,
                  'page': page_of.get(f), 'desc': desc_of.get(f, '')})

seed_files = {p: {it['file'] for it in seeds[p]} for p in PEOPLE}
for it in items:
    it['seed'] = [p for p in PEOPLE if it['file'] in seed_files.get(p, set())]

TPL = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>真值表 v2 核对</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
     background:#f6f7f9;color:#1f2328}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #e3e4e8;
       padding:9px 16px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0}
input[type=search],select{padding:5px 9px;border:1px solid #e3e4e8;border-radius:6px;font-size:13px}
button{padding:5px 11px;border:1px solid #e3e4e8;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}
button.p{background:#2563eb;color:#fff;border-color:#2563eb}
button.on{background:#f59e0b;border-color:#f59e0b;color:#fff}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(116px,1fr));gap:9px}
.card{background:#fff;border:1px solid #e3e4e8;border-radius:8px;padding:5px;
      display:flex;flex-direction:column;gap:3px;cursor:pointer}
.card img{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:4px;background:#eee}
.card .m{font-size:11px;color:#6b7280;line-height:1.35}
.card .p{font-size:12px;font-weight:600}
.card select{font-size:12px;padding:2px 3px;border:1px solid #e3e4e8;border-radius:5px}
.card.ok{border-color:#16a34a;box-shadow:0 0 0 2px #dcfce7}
.card.seed{border-color:#e6a700;box-shadow:0 0 0 2px #fef3c7}
.card.sel{outline:3px solid #2563eb;outline-offset:1px}
.page{margin:14px 16px 0}
.page h3{font-size:14px;margin:0 0 6px;color:#374151}
.meta{color:#6b7280;font-size:12px}
dialog{border:0;border-radius:10px;padding:0;width:min(720px,92vw)}
</style></head><body>
<header>
  <h1>真值表 v2 核对</h1>
  <input type="search" id="q" placeholder="搜文件/页码/描述" style="width:170px">
  <select id="who">
    <option value="">全部人物</option>
    __PEOPLE__
  </select>
  <select id="sort">
    <option value="page">按页码</option>
    <option value="-score">按分数降序</option>
  </select>
  <button id="view">按页分组</button>
  <button id="amb">只看易混</button>
  <button id="exp" class="p">导出确认结果</button>
  <span class="meta" id="stat"></span>
</header>
<div class="meta" style="padding:7px 16px" id="head"></div>
<div id="list" style="padding:0 16px 24px"></div>
<dialog id="dlg">
  <div style="padding:12px 16px;border-bottom:1px solid #e3e4e8;font-weight:600">导出结果</div>
  <div style="padding:12px 16px"><textarea id="out" style="width:100%;height:300px;
       font-family:ui-monospace,Consolas,monospace"></textarea></div>
  <div style="padding:12px 16px;border-top:1px solid #e3e4e8;text-align:right">
    <button id="dl">下载 JSON</button> <button id="cl" class="p">关闭</button></div>
</dialog>
<script>
const DATA = __DATA__;
const PEOPLE = __PEOPLE__;
let pick = {}, sel = -1, view = 'page';
try { const s = localStorage.getItem('truth-v2'); if (s) pick = JSON.parse(s); } catch(e){}
const save = () => localStorage.setItem('truth-v2', JSON.stringify(pick));
const esc = s => (s||'').replace(/[<>&"]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[c]));
const curOf = it => (it.file in pick) ? pick[it.file] : it.person;
const opts = (sel) => '<option value="">（不是这四人）</option>' +
  PEOPLE.map(p=>'<option value="'+p+'"'+(sel===p?' selected':'')+'>'+p+'</option>').join('');

function card(it, i){
  const cur = curOf(it);
  const cls = (it.seed && it.seed.length) ? 'seed' : (cur ? 'ok' : '');
  return '<div class="card '+cls+(i===sel?' sel':'')+'" data-i="'+i+'" data-f="'+esc(it.file)+'">'+
    '<img src="../'+esc(it.file)+'" loading="lazy">'+
    '<div class="m">p'+it.page+' · '+it.score.toFixed(2)+
    (it.margin?' · 差'+it.margin.toFixed(2):'')+
    (it.seed&&it.seed.length?'<br>★种子('+it.seed.join(',')+')':'')+
    '<br>'+esc(it.desc.slice(0,16))+'</div>'+
    '<div class="p">'+(cur||'未定')+'</div>'+
    '<select data-f="'+esc(it.file)+'">'+opts(cur)+'</select></div>';
}
function filtered(){
  const q = document.getElementById('q').value.trim();
  const who = document.getElementById('who').value;
  const amb = document.getElementById('amb').dataset.on === '1';
  let items = DATA.filter(it => !q || (it.file+' '+it.page+' '+it.desc).includes(q));
  if (who) items = items.filter(it => curOf(it) === who);
  if (amb) items = items.filter(it => it.margin < 0.05);
  const so = document.getElementById('sort').value;
  items.sort((a,b)=> so==='page' ? (a.page-b.page || b.score-a.score) : (b.score-a.score));
  return items;
}
function render(){
  const items = filtered();
  if (view === 'page'){
    const byPage = {};
    items.forEach(it => { (byPage[it.page] = byPage[it.page] || []).push(it); });
    const html = Object.keys(byPage).map(pg =>
      '<div class="page"><h3>p'+pg+' ｜ '+byPage[pg].length+' 张</h3><div class="grid">'+
      byPage[pg].map(it => card(it, items.indexOf(it))).join('')+'</div></div>').join('');
    document.getElementById('list').innerHTML = html || '<div class="meta" style="padding:16px">没有符合条件的条目</div>';
  } else {
    document.getElementById('list').innerHTML = '<div class="grid">'+
      items.map(it => card(it, items.indexOf(it))).join('')+'</div>';
  }
  bind();
  const n = Object.keys(pick).filter(k=>pick[k]).length;
  document.getElementById('stat').textContent = '候选 '+DATA.length+'｜已改 '+n+'｜显示 '+items.length;
  document.getElementById('head').innerHTML =
    '绿框=已确认；黄框=40 张种子。<b>键盘</b>：←/→ 选卡，1清凝 2老君 3无限 4玄离 0置空，Enter 跳到下一个未定的。'+
    '「只看易混」筛出与次选分差&lt;0.05 的（老君↔无限最容易混）。';
}
function bind(){
  document.querySelectorAll('select[data-f]').forEach(s=>{
    s.onchange = e => { e.stopPropagation(); pick[s.dataset.f]=s.value; save(); render(); };
  });
  document.querySelectorAll('.card').forEach(c=>{
    c.onclick = e => {
      if (e.target.tagName === 'SELECT') return;
      sel = +c.dataset.i; render();
    };
  });
}
document.getElementById('q').oninput = render;
document.getElementById('who').onchange = render;
document.getElementById('sort').onchange = render;
document.getElementById('view').onclick = e => {
  view = view === 'page' ? 'flat' : 'page';
  e.target.textContent = view === 'page' ? '按页分组' : '平铺';
  e.target.classList.toggle('on', view === 'flat');
  render();
};
document.getElementById('amb').onclick = e => {
  e.target.dataset.on = e.target.dataset.on === '1' ? '0' : '1';
  e.target.classList.toggle('on', e.target.dataset.on === '1');
  render();
};
document.getElementById('exp').onclick = ()=>{
  const a={}, rej=[];
  for(const it of DATA){
    const cur = curOf(it);
    if (cur) a[it.file]=cur; else rej.push(it.file);
  }
  document.getElementById('out').value = JSON.stringify({assign:a, reject:rej}, null, 1);
  document.getElementById('dlg').showModal();
};
document.getElementById('cl').onclick = ()=>document.getElementById('dlg').close();
document.getElementById('dl').onclick = ()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([document.getElementById('out').value],{type:'application/json'}));
  a.download='真值表v2确认.json'; a.click();
};
document.addEventListener('keydown', e=>{
  if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
  const items = filtered();
  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft'){
    sel = Math.max(0, Math.min(items.length-1, sel + (e.key==='ArrowRight'?1:-1)));
    render(); e.preventDefault();
  } else if ('0123456789'.includes(e.key) && sel >= 0 && items[sel]){
    const k = +e.key;
    if (k === 0) delete pick[items[sel].file];
    else if (k <= 4) pick[items[sel].file] = PEOPLE[k-1];
    save(); render(); e.preventDefault();
  } else if (e.key === 'Enter'){
    const nxt = items.findIndex((it,i) => i > sel && !curOf(it));
    if (nxt >= 0) sel = nxt;
    render(); e.preventDefault();
  }
});
render();
</script></body></html>"""

html = (TPL.replace('__DATA__', json.dumps(items, ensure_ascii=False))
       .replace('__PEOPLE__', json.dumps(PEOPLE, ensure_ascii=False)))
out = OUT
io.open(out, 'w', encoding='utf-8').write(html)
print('生成 %s（%.1f KB）：候选 %d 条' % (out, os.path.getsize(out) / 1024, len(items)))
