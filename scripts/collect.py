#!/usr/bin/env python3
"""Sparse-clone each repo's skill dirs into CLONES, parse SKILL.md frontmatter -> records.json (resumable).
usage: collect.py scan.json meta.json clones_dir records.json"""
import json, subprocess, sys, os, hashlib, concurrent.futures as cf, re
sys.path.insert(0, os.path.dirname(__file__)); from frontmatter import parse
scan_f, meta_f, CL, out = sys.argv[1:5]
scan = json.load(open(scan_f)); meta = json.load(open(meta_f))
recs = json.load(open(out)) if os.path.exists(out) else {}
def run(*a, **k): return subprocess.run(a, capture_output=True, text=True, timeout=k.get("t", 300))
def do(fn):
    s = scan[fn]; d = os.path.join(CL, fn.replace("/", "__"))
    dirs = sorted({os.path.dirname(p) for p in s["skills"]})
    try:
        if not os.path.isdir(os.path.join(d, ".git")):
            r = run("git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", f"https://github.com/{fn}.git", d)
            if r.returncode: return fn, {"error": r.stderr[-200:]}
        sub = [x for x in dirs if x]
        p = subprocess.run(["git", "-C", d, "sparse-checkout", "set", "--cone", "--stdin"], input="\n".join(sub), capture_output=True, text=True, timeout=300)
        r = run("git", "-C", d, "checkout", "-q", t=900)
        if r.returncode: return fn, {"error": r.stderr[-200:]}
        sha = run("git", "-C", d, "rev-parse", "HEAD").stdout.strip()
    except subprocess.TimeoutExpired:
        return fn, {"error": "timeout"}
    skills = []
    for p in s["skills"]:
        fp = os.path.join(d, p)
        if not os.path.isfile(fp) or os.path.islink(fp) or os.path.getsize(fp) > 1_000_000: continue
        txt = open(fp, encoding="utf8", errors="replace").read()
        fm = parse(txt)
        name, desc = fm.get("name"), fm.get("description")
        if not isinstance(name, str) or not isinstance(desc, str) or not name.strip() or len(desc.strip()) < 10: continue
        norm = re.sub(r"\s+", " ", txt).strip().lower()
        skills.append({"path": p, "dir": os.path.dirname(p), "name": name.strip()[:120], "description": desc.strip()[:1500],
                       "hash": hashlib.sha1(norm.encode()).hexdigest(), "bytes": len(txt)})
    return fn, {"sha": sha, "skills": skills}
todo = [fn for fn, v in scan.items() if v.get("skills") and fn not in recs and not meta.get(fn, {}).get("fork") and not meta.get(fn, {}).get("archived")]
print(len(todo), "repos to collect", file=sys.stderr)
with cf.ThreadPoolExecutor(8) as ex:
    for i, (fn, v) in enumerate(ex.map(do, todo)):
        recs[fn] = v
        if i % 25 == 0: json.dump(recs, open(out, "w")); print(i, fn, len(v.get("skills", [])), v.get("error", ""), file=sys.stderr)
json.dump(recs, open(out, "w"))
print(sum(len(v.get("skills", [])) for v in recs.values()), "valid skills from", len(recs), "repos")
