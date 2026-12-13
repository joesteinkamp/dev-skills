#!/usr/bin/env python3
"""Extract github repo links from awesome-list READMEs. usage: harvest_lists.py out.json owner/repo ..."""
import json, re, subprocess, sys, base64
out = sys.argv[1]; found = {}
for lst in sys.argv[2:]:
    r = subprocess.run(["gh","api",f"repos/{lst}/readme"],capture_output=True,text=True)
    if r.returncode: print("miss", lst, file=sys.stderr); continue
    txt = base64.b64decode(json.loads(r.stdout)["content"]).decode("utf8","replace")
    n=0
    for m in re.finditer(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", txt):
        o, rp = m.group(1), m.group(2).removesuffix(".git")
        if o.lower() in ("sponsors","orgs","topics","features","marketplace","settings","apps"): continue
        fn=f"{o}/{rp}"; found.setdefault(fn, []).append(lst); n+=1
    print(lst, n, file=sys.stderr)
json.dump(found, open(out,"w"), indent=0); print(len(found))
