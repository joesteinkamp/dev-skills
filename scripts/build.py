#!/usr/bin/env python3
"""Dedupe, classify, select, vendor, and write catalogs.
usage: build.py records.json meta.json clones_dir external.jsonl [--min-stars N] [--no-copy]"""
import json, sys, os, shutil, re, argparse, collections
sys.path.insert(0, os.path.dirname(__file__)); from classify import classify, NAMES
ap = argparse.ArgumentParser(); ap.add_argument("records"); ap.add_argument("meta"); ap.add_argument("clones"); ap.add_argument("external")
ap.add_argument("--min-stars", type=int, default=0); ap.add_argument("--no-copy", action="store_true"); a = ap.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
recs = json.load(open(a.records)); meta = json.load(open(a.meta))
MAX_FILE, MAX_DIR = 1_000_000, 8_000_000
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
# ---- gather + dedupe
cands = []
for fn, v in recs.items():
    m = meta.get(fn, {}); stars = m.get("stargazers_count") or 0
    for s in v.get("skills", []):
        cands.append({**s, "repo": fn, "stars": stars, "sha": v["sha"], "license": m.get("license"), "pushed_at": m.get("pushed_at")})
cands.sort(key=lambda c: (-c["stars"], c["pushed_at"] or ""), reverse=False)
seen_h, seen_nd, uniq = set(), set(), []
for c in cands:
    nd = (re.sub(r"[^a-z0-9]", "", c["name"].lower()), re.sub(r"\s+", " ", c["description"].lower())[:160])
    if c["hash"] in seen_h or nd in seen_nd: continue
    seen_h.add(c["hash"]); seen_nd.add(nd); uniq.append(c)
for c in uniq:
    c["category"], c["tags"] = classify(c["name"], c["description"], c["dir"])
dev = [c for c in uniq if c["category"] != "non-dev" and c["stars"] >= a.min_stars]
nondev = [c for c in uniq if c["category"] == "non-dev"]
print(f"candidates={len(cands)} unique={len(uniq)} dev(>= {a.min_stars}★)={len(dev)} nondev={len(nondev)}", file=sys.stderr)
# ---- vendor copy
def copy_dir(src, dst):
    total = 0; files = 0
    for base, dirs, fs in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(base, d))]
        for f in fs:
            p = os.path.join(base, f)
            if os.path.islink(p): continue
            sz = os.path.getsize(p)
            if sz > MAX_FILE or total + sz > MAX_DIR: continue
            rel = os.path.relpath(p, src); q = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copyfile(p, q); total += sz; files += 1
    return files
catalog = []
if not a.no_copy:
    shutil.rmtree(os.path.join(ROOT, "vendor"), ignore_errors=True)
for c in dev:
    o, r = c["repo"].split("/", 1)
    vpath = os.path.join("vendor", o, r, c["dir"]) if c["dir"] else os.path.join("vendor", o, r, "_root")
    if not a.no_copy:
        src = os.path.join(a.clones, c["repo"].replace("/", "__"), c["dir"])
        if c["dir"] == "":  # root skill: only top-level files
            os.makedirs(os.path.join(ROOT, vpath), exist_ok=True)
            for f in os.listdir(src):
                p = os.path.join(src, f)
                if os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) < MAX_FILE: shutil.copyfile(p, os.path.join(ROOT, vpath, f))
        else:
            copy_dir(src, os.path.join(ROOT, vpath))
        repo_root = os.path.join(a.clones, c["repo"].replace("/", "__"))
        for f in os.listdir(repo_root):
            if f.upper().startswith(("LICENSE", "LICENCE", "COPYING")) and os.path.isfile(os.path.join(repo_root, f)):
                d = os.path.join(ROOT, "vendor", o, r, f)
                if not os.path.exists(d): shutil.copyfile(os.path.join(repo_root, f), d)
    catalog.append({"name": c["name"], "description": c["description"], "category": c["category"], "tags": c["tags"],
        "repo": c["repo"], "path": c["path"], "vendored_path": vpath, "source_url": f"https://github.com/{c['repo']}/tree/{c['sha']}/{c['dir']}".rstrip("/"),
        "commit": c["sha"], "license": c["license"], "stars": c["stars"], "pushed_at": c["pushed_at"]})
catalog.sort(key=lambda x: (x["category"], -x["stars"], x["name"].lower()))
# ---- external (link-only)
ext, ext_seen = [], set()
vend_repos = {c["repo"].lower() for c in catalog}
if os.path.exists(a.external):
    for ln in open(a.external):
        try: e = json.loads(ln)
        except Exception: continue
        key = (e.get("url") or "").lower().rstrip("/")
        gh = e.get("github_url") or ""
        m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", gh)
        if m and f"{m.group(1)}/{m.group(2)}".lower().removesuffix(".git") in vend_repos and not e.get("_keep"): continue
        if not key or key in ext_seen or not e.get("name"): continue
        ext_seen.add(key)
        cat, tags = classify(e.get("name", ""), e.get("description") or "")
        if cat == "non-dev": continue
        ext.append({**{k: e.get(k) for k in ("name", "description", "url", "github_url", "author", "source", "stars")}, "category": cat, "tags": tags})
json.dump(catalog, open(os.path.join(ROOT, "catalog.json"), "w"), indent=1, ensure_ascii=False)
json.dump(ext, open(os.path.join(ROOT, "external.json"), "w"), indent=1, ensure_ascii=False)
# ---- markdown
def esc(s): return (s or "").replace("|", "\\|").replace("\n", " ")[:220]
by = collections.defaultdict(list); exby = collections.defaultdict(list)
for c in catalog: by[c["category"]].append(c)
for e in ext: exby[e["category"]].append(e)
os.makedirs(os.path.join(ROOT, "categories"), exist_ok=True)
for f in os.listdir(os.path.join(ROOT, "categories")): os.remove(os.path.join(ROOT, "categories", f))
order = [k for k in NAMES if k != "non-dev"]
for k in order:
    if not by[k] and not exby[k]: continue
    L = [f"# {NAMES[k]}\n", f"{len(by[k])} vendored skills · {len(exby[k])} link-only entries. Sorted by source-repo stars.\n", "## Vendored (in this repo)\n",
         "| Skill | Description | Source | ★ | License |", "|---|---|---|---|---|"]
    for c in by[k]:
        L.append(f"| [{esc(c['name'])}](../{c['vendored_path']}/) | {esc(c['description'])} | [{c['repo']}]({c['source_url']}) | {c['stars']} | {c['license'] or '—'} |")
    if exby[k]:
        L += ["\n## Link-only (outside GitHub or not vendorable)\n", "| Skill | Description | Where found |", "|---|---|---|"]
        for e in exby[k]:
            L.append(f"| [{esc(e['name'])}]({e['url']}) | {esc(e.get('description'))} | {e.get('source') or ''} |")
    open(os.path.join(ROOT, "categories", f"{k}.md"), "w").write("\n".join(L) + "\n")
rows = "\n".join(f"| [{NAMES[k]}](categories/{k}.md) | {len(by[k])} | {len(exby[k])} |" for k in order if by[k] or exby[k])
srcs = collections.Counter(e.get("source") or "?" for e in ext)
open(os.path.join(ROOT, "README.md"), "w").write(f"""# Dev Skills Collection

A curated, categorized collection of **{len(catalog) + len(ext):,} software-development agent skills**: {len(catalog):,} vendored from public GitHub repos (SKILL.md format) and {len(ext):,} link-only entries from marketplaces, social posts, and the web.

- `vendor/<owner>/<repo>/<skill>/`: vendored skill folders, copied verbatim at a pinned commit, with the source repo's LICENSE file beside them
- `catalog.json`: vendored skills (name, description, category, tags, source URL, commit, license, stars)
- `external.json`: link-only entries (name, description, url, github_url, source)
- `categories/*.md`: browsable tables per category
- `scripts/`: the pipeline that built this (discover, scan, collect, build)

## Categories

| Category | Vendored | Link-only |
|---|---|---|
{rows}
| **Total** | **{len(catalog):,}** | **{len(ext):,}** |

## How this was built

1. Discovery: GitHub repo search (skill-related topics and keywords), every repo linked from the major awesome lists, and research on skill marketplaces, X, LinkedIn, Reddit, HN, and blogs.
2. Scan: the git trees API lists every `SKILL.md` in each candidate repo. Forks and archived repos are dropped.
3. Collect: a shallow sparse clone of only the skill directories. A skill is kept only when its frontmatter has `name` and `description`.
4. Dedupe: by normalized SKILL.md content hash and by name+description. The copy from the highest-starred repo wins.
5. Classify: keyword rules on name, path, and description give one primary category plus tags. Non-development skills (marketing, finance, media, etc.) are excluded.
6. "Best" is approximated by source-repo stars plus presence in curated lists. It is not a hand review.

## Caveats

- **Licenses vary per source repo.** See the `license` field and each repo's LICENSE file. Repos with no license (`null`) grant no redistribution rights: keep this collection private, or drop those entries before publishing it.
- Vendored skills are **untrusted third-party content**. Read a skill, including any scripts it ships, before installing it into an agent.
- Classification is automatic and keyword-based. Expect some miscategorized entries.

Link-only sources: {", ".join(f"{k} ({v})" for k, v in srcs.most_common(25))}
""")
print(json.dumps({"vendored": len(catalog), "external": len(ext), "total": len(catalog) + len(ext), "per_category": {k: len(by[k]) for k in order}}, indent=1))
