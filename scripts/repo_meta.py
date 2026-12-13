#!/usr/bin/env python3
"""Batch-fetch repo metadata via GraphQL. usage: repo_meta.py in.json(list or dict of full_names) out.json"""
import json, subprocess, sys, re
names = list(json.load(open(sys.argv[1]))); out = {}
for i in range(0, len(names), 50):
    chunk = names[i:i+50]; parts = []
    for j, fn in enumerate(chunk):
        o, r = fn.split("/", 1)
        parts.append(f'r{j}: repository(owner: {json.dumps(o)}, name: {json.dumps(r)}) {{ nameWithOwner url description stargazerCount pushedAt isArchived isFork licenseInfo {{ spdxId }} defaultBranchRef {{ name }} repositoryTopics(first:10) {{ nodes {{ topic {{ name }} }} }} }}')
    q = "query {" + " ".join(parts) + "}"
    r = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True, text=True)
    data = (json.loads(r.stdout or "{}").get("data") or {})
    for j, fn in enumerate(chunk):
        v = data.get(f"r{j}")
        if not v: continue
        out[v["nameWithOwner"]] = {"full_name": v["nameWithOwner"], "html_url": v["url"], "description": v["description"],
            "stargazers_count": v["stargazerCount"], "pushed_at": v["pushedAt"], "archived": v["isArchived"], "fork": v["isFork"],
            "license": (v["licenseInfo"] or {}).get("spdxId"), "default_branch": (v["defaultBranchRef"] or {}).get("name"),
            "topics": [n["topic"]["name"] for n in v["repositoryTopics"]["nodes"]], "queries": ["awesome-list"]}
    print(i, len(out), file=sys.stderr)
json.dump(out, open(sys.argv[2], "w"), indent=0); print(len(out))
