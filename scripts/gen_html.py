#!/usr/bin/env python3
"""Generate index.html: a self-contained, filterable browser over catalog.json + external.json."""
import json, os, sys, html
sys.path.insert(0, os.path.dirname(__file__)); from classify import NAMES
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cat = json.load(open(os.path.join(ROOT, "catalog.json"))); ext = json.load(open(os.path.join(ROOT, "external.json")))
rows = [{"n": c["name"], "d": c["description"][:300], "c": c["category"], "k": "v", "u": c["vendored_path"] + "/" + c["path"].split("/")[-1],
         "s": c["source_url"], "r": c["repo"], "st": c["stars"], "l": c["license"] or "", "q": c.get("quality")} for c in cat]
rows += [{"n": e["name"], "d": (e.get("description") or "")[:300], "c": e["category"], "k": "x", "u": e["url"],
          "s": e.get("github_url") or "", "r": e.get("source") or "", "st": e.get("stars"), "l": "", "q": None} for e in ext]
names = {k: v for k, v in NAMES.items() if k not in ("non-dev", "other-dev")}
data = json.dumps({"rows": rows, "names": names}, ensure_ascii=False).replace("<", "\\u003c")
page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dev Skills Collection</title><style>
:root{color-scheme:light dark;--bg:#fbfbfa;--fg:#1b1b1a;--mut:#5f5e5a;--line:#e3e2de;--acc:#2f5bd3;--chip:#efeee9}
@media(prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecebe7;--mut:#a3a29c;--line:#2e2d2b;--acc:#8aa8ff;--chip:#24231f}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg)}
header{padding:28px 24px 12px;max-width:1200px;margin:auto}h1{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}
.sub{color:var(--mut);margin:0}.bar{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);z-index:1}
.bar>div{max-width:1200px;margin:auto;padding:12px 24px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
input,select{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg)}
input{flex:1;min-width:220px}input:focus-visible,select:focus-visible,a:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
main{max-width:1200px;margin:auto;padding:8px 24px 60px}.count{color:var(--mut);font-size:13px}
.cats{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 4px}.cats button{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--chip);color:var(--fg);border-radius:999px;padding:4px 10px;cursor:pointer;min-height:32px}
.cats button[aria-pressed=true]{background:var(--acc);color:var(--bg);border-color:var(--acc)}
article{padding:12px 0;border-bottom:1px solid var(--line)}article h2{font-size:16px;margin:0}article a{color:var(--acc);text-decoration:none}article a:hover{text-decoration:underline}
.meta{font-size:12.5px;color:var(--mut);display:flex;gap:12px;flex-wrap:wrap;margin-top:2px}.d{margin:4px 0 0;color:var(--fg)}
.tag{font-size:11px;padding:1px 7px;border-radius:999px;background:var(--chip)}
</style></head><body><header><h1>Dev Skills Collection</h1><p class="sub" id="sum"></p></header>
<div class="bar"><div><label for="q" class="count" style="position:absolute;left:-9999px">Search</label><input id="q" type="search" placeholder="Search skills, repos, descriptions…">
<label for="kind" style="position:absolute;left:-9999px">Kind</label><select id="kind"><option value="">Vendored + link-only</option><option value="v">Vendored only</option><option value="x">Link-only only</option></select>
<span class="count" id="cnt" aria-live="polite"></span></div></div>
<main><div class="cats" id="cats" role="group" aria-label="Category filter"></div><div id="list"></div></main>
<script id="data" type="application/json">__DATA__</script><script>
const D=JSON.parse(document.getElementById('data').textContent),R=D.rows,N=D.names;let cat='';
const safe=u=>/^(https?:\\/\\/|vendor\\/)/i.test(String(u||''))?u:'#';const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
document.getElementById('sum').textContent=`${R.filter(r=>r.k=='v').length.toLocaleString()} vendored skills · ${R.filter(r=>r.k=='x').length.toLocaleString()} link-only entries · ${new Set(R.map(r=>r.c)).size} categories`;
const cats=document.getElementById('cats');const counts={};R.forEach(r=>counts[r.c]=(counts[r.c]||0)+1);
const mk=(k,l)=>{const b=document.createElement('button');b.textContent=l;b.setAttribute('aria-pressed',k===cat);b.onclick=()=>{cat=k;[...cats.children].forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed','true');draw()};cats.appendChild(b)};
mk('','All');Object.entries(N).filter(([k])=>counts[k]).forEach(([k,v])=>mk(k,`${v} (${counts[k]})`));
function draw(){const q=document.getElementById('q').value.toLowerCase().trim(),kd=document.getElementById('kind').value;
const f=R.filter(r=>(!cat||r.c==cat)&&(!kd||r.k==kd)&&(!q||(r.n+' '+r.d+' '+r.r).toLowerCase().includes(q)));
document.getElementById('cnt').textContent=`${f.length.toLocaleString()} shown`;
document.getElementById('list').innerHTML=f.slice(0,400).map(r=>`<article><h2><a href="${esc(safe(r.u))}">${esc(r.n)}</a></h2><div class="meta"><span class="tag">${r.k=='v'?'vendored':'link-only'}</span><span>${esc(N[r.c]||r.c)}</span><span>${esc(r.r)}</span>${r.st?`<span>★ ${esc(Number(r.st).toLocaleString())}</span>`:''}${r.l?`<span>${esc(r.l)}</span>`:''}${r.s?`<a href="${esc(safe(r.s))}">source</a>`:''}</div><p class="d">${esc(r.d)}</p></article>`).join('')+(f.length>400?`<p class="count">Showing first 400 — refine the search.</p>`:'');}
document.getElementById('q').oninput=draw;document.getElementById('kind').onchange=draw;draw();
</script></body></html>"""
open(os.path.join(ROOT, "index.html"), "w").write(page.replace("__DATA__", data))
print("index.html", len(rows), "rows")
