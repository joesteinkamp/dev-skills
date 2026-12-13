#!/usr/bin/env python3
"""API-free scan: blobless shallow clone + git ls-tree to find SKILL.md (avoids REST rate limits).
usage: scan_git.py repos.json out.json clones_dir"""
import json, subprocess, sys, os, concurrent.futures as cf
src, out, CL = sys.argv[1:4]
repos = json.load(open(src)); res = json.load(open(out)) if os.path.exists(out) else {}
def scan(fn):
    d = os.path.join(CL, fn.replace("/", "__"))
    if not os.path.isdir(os.path.join(d, ".git")):
        try:
            r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", f"https://github.com/{fn}.git", d], capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            import shutil; shutil.rmtree(d, ignore_errors=True); return fn, {"error": "clone timeout"}
        if r.returncode: return fn, {"error": r.stderr[-200:]}
    r = subprocess.run(["git", "-C", d, "ls-tree", "-r", "--name-only", "HEAD"], capture_output=True, text=True)
    paths = r.stdout.splitlines()
    return fn, {"skills": [p for p in paths if p.split("/")[-1].lower() == "skill.md"], "license_files": [p for p in paths if "/" not in p and p.upper().startswith(("LICENSE", "LICENCE", "COPYING"))]}
todo = [k for k in repos if k not in res]
with cf.ThreadPoolExecutor(8) as ex:
    for i, (fn, v) in enumerate(ex.map(scan, todo)):
        res[fn] = v
        if i % 50 == 0: json.dump(res, open(out, "w")); print(i, len(todo), file=sys.stderr)
json.dump(res, open(out, "w"))
print(sum(1 for v in res.values() if v.get("skills")), "repos with skills;", sum(len(v.get("skills", [])) for v in res.values()), "files")
