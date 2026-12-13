#!/usr/bin/env python3
"""For each candidate repo, list SKILL.md paths via the git trees API.
usage: scan_trees.py repos.json out.json   (repos.json: {full_name: meta})  -- resumable"""
import json, subprocess, sys, os, concurrent.futures as cf
src, out = sys.argv[1], sys.argv[2]
repos = json.load(open(src))
res = json.load(open(out)) if os.path.exists(out) else {}
res = {k: v for k, v in res.items() if "rate limit" not in v.get("error", "").lower()}
todo = [r for r in repos if r not in res]
def scan(fn):
    r = subprocess.run(["gh","api",f"repos/{fn}/git/trees/HEAD?recursive=1"],capture_output=True,text=True)
    if r.returncode != 0:
        if "rate limit" in r.stderr.lower(): return fn, None  # retry on next run
        return fn, {"error": r.stderr.strip()[:200]}
    d = json.loads(r.stdout)
    paths = [t["path"] for t in d.get("tree",[]) if t["type"]=="blob" and t["path"].split("/")[-1].lower()=="skill.md"]
    lic = [t["path"] for t in d.get("tree",[]) if t["type"]=="blob" and "/" not in t["path"] and t["path"].upper().startswith(("LICENSE","LICENCE","COPYING"))]
    return fn, {"skills": paths, "truncated": d.get("truncated",False), "license_files": lic, "tree_sha": d.get("sha")}
with cf.ThreadPoolExecutor(8) as ex:
    for i,(fn,v) in enumerate(ex.map(scan, todo)):
        if v is None: continue
        res[fn]=v
        if i%50==0:
            json.dump(res,open(out,"w")); print(i,len(todo),file=sys.stderr)
json.dump(res,open(out,"w"),indent=0)
print(sum(1 for v in res.values() if v.get("skills")), "repos with skills;", sum(len(v.get("skills",[])) for v in res.values()), "SKILL.md files")
