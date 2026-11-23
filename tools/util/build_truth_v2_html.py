# -*- coding: utf-8 -*-
"""生成 chars/真值表v2核对.html：926 条候选归属，人工逐条确认/改判。

导出：{"assign": {"文件": "人物"}, "reject": ["文件", ...]}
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

D = json.load(open('data/truth_v2.json', encoding='utf-8'))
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
items.sort(key=lambda x: (-x['score'], x['file']))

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
       padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0}
input[type=search],select{padding:6px 10px;border:1px solid #e3e4e8;border-radius:6px}
button{padding:6px 12px;border:1px solid #e3e4e8;background:#fff;border-radius:6px;cursor:pointer}
button.p{background:#2563eb;color:#fff;border-color:#2563eb}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(118px,1fr));gap:10px;
      padding:0 16px 24px}
.card{background:#fff;border:1px solid #e3e4e8;border-radius:8px;padding:6px;
      display:flex;flex-direction:column;gap:4px}
.card img{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:4px;background:#eee}
.card .m{font-size:11px;color:#6b7280;line-height:1.35}
.card select{font-size:12px;padding:3px 4px;border:1px solid #e3e4e8;border-radius:5px}
.card.ok{border-color:#16a34a;box-shadow:0 0 0 2px #dcfce7}
.card.seed{border-color:#e6a700;box-shadow:0 0 0 2px #fef3c7}
.meta{color:#6b7280;font-size:12px}
dialog{border:0;border-radius:10px;padding:0;width:min(720px,92vw)}
</style></head><body>
<header>
  <h1>真值表 v2 核对</h1>
  <input type="search" id="q" placeholder="搜文件/页码/描述">
  <select id="who">
    <option value="">全部人物</option>
    __PEOPLE__
    <option value="__NONE__">置为「不是这四人」</option>
  </select>
  <select id="sort">
    <option value="-score">按分数降序</option>
    <option value="page">按页码</option>
  </select>
  <button id="seedOnly">只看种子</button>
  <button id="exp" class="p">导出确认结果</button>
  <span class="meta" id="stat"></span>
</header>
<div class="meta" style="padding:8px 16px" id="head"></div>
<div class="grid" id="list"></div>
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
let pick = {};
try { const s = localStorage.getItem('truth-v2'); if (s) pick = JSON.parse(s); } catch(e){}
const save = () => localStorage.setItem('truth-v2', JSON.stringify(pick));
const esc = s => (s||'').replace(/[<>&"]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[c]));
const opts = (sel) => '<option value="">（不是这四人）</option>' +
  PEOPLE.map(p=>'<option value="'+p+'"'+(sel===p?' selected':'')+'>'+p+'</option>').join('');

function card(it){
  const cur = (it.file in pick) ? pick[it.file] : it.person;
  const cls = (it.seed && it.seed.length) ? 'seed' : (cur ? 'ok' : '');
  return '<div class="card '+cls+'"><img src="../'+esc(it.file)+'" loading="lazy">'+
    '<div class="m">p'+it.page+' · '+it.score.toFixed(2)+
    (it.margin?' · 差'+it.margin.toFixed(2):'')+
    (it.seed&&it.seed.length?'<br>★种子('+it.seed.join(',')+')':'')+
    '<br>'+esc(it.desc.slice(0,18))+'</div>'+
    '<select data-f="'+esc(it.file)+'">'+opts(cur)+'</select></div>';
}
function render(){
  const q = document.getElementById('q').value.trim();
  const who = document.getElementById('who').value;
  const so = document.getElementById('sort').value;
  let items = DATA.filter(it => !q || (it.file+' '+it.page+' '+it.desc).includes(q));
  if (who === '__NONE__') items = items.filter(it => !((it.file in pick) ? pick[it.file] : it.person));
  else if (who) items = items.filter(it => ((it.file in pick) ? pick[it.file] : it.person) === who);
  if (document.getElementById('seedOnly').dataset.on === '1')
    items = items.filter(it => it.seed && it.seed.length);
  items.sort((a,b)=> so==='page' ? (a.page-b.page) : (b.score-a.score));
  document.getElementById('list').innerHTML = items.map(card).join('');
  document.querySelectorAll('select[data-f]').forEach(s=>{
    s.onchange = ()=>{ pick[s.dataset.f]=s.value; save(); render(); };
  });
  const n = Object.keys(pick).filter(k=>pick[k]).length;
  document.getElementById('stat').textContent = '候选 '+DATA.length+' 条｜已改 '+n+' 条｜显示 '+items.length;
  document.getElementById('head').innerHTML =
    '绿框=你已确认；黄框=种子（40 张基准）。分数低的老君/无限最容易错，建议逐张看。';
}
document.getElementById('q').oninput = render;
document.getElementById('who').onchange = render;
document.getElementById('sort').onchange = render;
document.getElementById('seedOnly').onclick = (e)=>{
  e.target.dataset.on = e.target.dataset.on==='1' ? '0':'1'; render();
};
document.getElementById('exp').onclick = ()=>{
  const a={}, rej=[];
  for(const it of DATA){
    const cur = (it.file in pick) ? pick[it.file] : it.person;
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
render();
</script></body></html>"""

html = (TPL.replace('__DATA__', json.dumps(items, ensure_ascii=False))
       .replace('__PEOPLE__', json.dumps(PEOPLE, ensure_ascii=False)))
out = 'chars/真值表v2核对.html'
io.open(out, 'w', encoding='utf-8').write(html)
print('生成 %s（%.1f KB）：候选 %d 条' % (out, os.path.getsize(out) / 1024, len(items)))
