#!/usr/bin/env python3
"""Discover candidate skill repos via GitHub repo search (gh CLI). Output: data/repos_search.json"""
import json, subprocess, sys, time, os
OUT = sys.argv[1]
QUERIES = [
  "topic:claude-skills", "topic:agent-skills", "topic:claude-code-skills", "topic:claude-skill",
  "topic:agent-skill", "topic:skills-md", "topic:anthropic-skills", "topic:claude-code-plugin",
  "topic:claude-code-plugins", "topic:codex-skills", "topic:skill-md", "topic:claude-code",
  "topic:agentskills", "topic:ai-skills", "topic:cursor-skills", "topic:gemini-cli-skills",
  "claude skills in:name,description", "agent skills in:name,description", "SKILL.md in:readme",
  "awesome claude skills", "awesome agent skills", "awesome claude code", "claude code plugin marketplace",
  "skills for claude code", "codex skills", "claude-skills", "agent-skills", "skills collection claude",
  "\"SKILL.md\" in:description", "superpowers skills", "claude code subagents skills", "opencode skills",
]
seen = {}
for q in QUERIES:
    for page in range(1, 11):
        r = subprocess.run(["gh","api","-X","GET","search/repositories","-f",f"q={q} fork:false","-f","sort=stars","-f","per_page=100","-f",f"page={page}"],capture_output=True,text=True)
        if r.returncode != 0:
            if "rate limit" in r.stderr.lower() or "403" in r.stderr:
                time.sleep(65); continue
            print("ERR", q, page, r.stderr[:200], file=sys.stderr); break
        items = json.loads(r.stdout).get("items", [])
        for it in items:
            fn = it["full_name"]
            if fn not in seen:
                seen[fn] = {k: it.get(k) for k in ["full_name","html_url","description","stargazers_count","pushed_at","archived","fork","default_branch","topics"]}
                seen[fn]["license"] = (it.get("license") or {}).get("spdx_id")
                seen[fn]["queries"] = []
            seen[fn]["queries"].append(q)
        print(q, page, len(items), len(seen), file=sys.stderr)
        time.sleep(2.2)
        if len(items) < 100 or (it["stargazers_count"] if items else 0) < 3: break
json.dump(seen, open(OUT,"w"), indent=1)
print(len(seen))
