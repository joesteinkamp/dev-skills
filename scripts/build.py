#!/usr/bin/env python3
"""Two-stage builder.

  build.py select  --records R.json --meta M.json --external E.jsonl --lists L.json --out-dir D [--pool 3600]
      dedupe -> regex prefilter -> license/quality gates -> score -> D/candidates.json (ranked pool for LLM review)
      and index-all.json (every unique skill discovered, link-only, written to repo root)
  build.py final   --dir D --clones C --external E.jsonl [--target 2500] [--per-repo-cap 30] [--floor 60]
      reads D/candidates.json + D/labels/*.json (LLM review) -> vendor/, catalog.json, external.json,
      categories/*.md, README.md
"""
import argparse, collections, glob, json, math, os, re, shutil, stat, sys
sys.path.insert(0, os.path.dirname(__file__))
from classify import classify, NAMES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERMISSIVE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "CC0-1.0", "CC-BY-4.0",
              "Unlicense", "0BSD", "BSD-3-Clause-Clear", "Zlib", "CC-BY-SA-4.0", "LGPL-3.0", "GPL-3.0", "AGPL-3.0",
              "GPL-2.0", "LGPL-2.1", "EPL-2.0", "WTFPL", "BSL-1.0", "MIT-0", "Artistic-2.0", "EUPL-1.2"}
OFFICIAL = {"anthropics", "vercel-labs", "vercel", "google", "microsoft", "openai", "cloudflare", "stripe", "supabase",
            "getsentry", "expo", "huggingface", "hashicorp", "trailofbits", "neondatabase", "mongodb", "firebase",
            "netlify", "redis", "clickhouse", "github", "aws", "awslabs", "aws-samples", "nvidia", "datadog-labs",
            "auth0", "googlecloudplatform", "googleapis", "posit-dev", "figma", "docker", "elastic", "grafana",
            "snyk", "semgrep", "prisma", "temporalio", "dagger", "pulumi", "shopify", "twilio", "planetscale",
            "langchain-ai", "addyosmani", "mattpocock", "obra", "jetbrains", "remotion-dev", "better-auth"}
FIXTURE = re.compile(r"(^|/)(tests?/fixtures?|fixtures|testdata|test-fixtures)(/|$)", re.I)
# security-operations content (SOC, forensics, intrusion hunting) is not software development
SOC = re.compile(r"\bSOC\b|forensic|threat.hunt|phishing|exfiltrat|incident responder|\bBEC\b|malware analys|hardware.security|\bSIEM\b|intrusion|endpoint monitoring|suspicious sign-?in", re.I)
GENERATED = re.compile(r"via (rube|composio) mcp|rube mcp \(composio\)", re.I)
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tiff", ".psd", ".ttf", ".otf", ".woff",
              ".woff2", ".eot", ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".jar", ".mp3", ".mp4",
              ".wav", ".mov", ".avi", ".webm", ".ogg", ".flac", ".pdf", ".exe", ".dll", ".so", ".dylib", ".bin",
              ".pyc", ".class", ".o", ".a", ".wasm", ".sqlite", ".db", ".pkl", ".npy", ".parquet", ".onnx", ".pt"}
SECRET = re.compile(r"(^\.env)|(\.pem$)|(\.key$)|(^credentials)|(^id_rsa)|(^id_ed25519)|(\.p12$)|(\.pfx$)|(^\.npmrc$)|(^\.netrc$)", re.I)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "target"}
MAX_FILE, MAX_DIR = 500_000, 3_000_000


def mostly_non_latin(t):
    letters = [ch for ch in t if ch.isalpha()]
    return bool(letters) and sum(1 for ch in letters if ord(ch) > 0x24F) / len(letters) > 0.3


def norm_repo(u):
    m = re.match(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", u or "")
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}".lower() if m else None


def load_jsonl(p):
    out = []
    for f in p.split(","):
        if os.path.exists(f):
            for ln in open(f):
                try: out.append(json.loads(ln))
                except Exception: pass
    return out


# ---------------------------------------------------------------- select
def select(a):
    recs = json.load(open(a.records)); meta = json.load(open(a.meta)); metal = {k.lower(): v for k, v in meta.items()}
    ext = load_jsonl(a.external); lists = json.load(open(a.lists)) if a.lists and os.path.exists(a.lists) else {}
    list_count = collections.Counter({k.lower(): len(set(v)) for k, v in lists.items()})
    # marketplace/social mentions: per repo and per (repo, skill-name)
    rep_m, skill_m = collections.Counter(), collections.Counter()
    for e in ext:
        r = norm_repo(e.get("github_url"))
        if not r: continue
        rep_m[r] += 1
        skill_m[(r, re.sub(r"[^a-z0-9]", "", (e.get("name") or "").lower().split(":")[-1]))] += 1
    nsk = {fn: len(v.get("skills", [])) for fn, v in recs.items()}
    cands = []
    for fn, v in recs.items():
        m = metal.get(fn.lower(), {})
        for s in v.get("skills", []):
            cands.append({**s, "repo": fn, "stars": m.get("stargazers_count") or 0, "sha": v["sha"],
                          "license": m.get("license"), "pushed_at": m.get("pushed_at"),
                          "aggregator": nsk[fn] > 300 or "awesome" in fn.lower()})
    cands.sort(key=lambda c: (c["aggregator"], -c["stars"]))
    seen_h, seen_nd, uniq = set(), set(), []
    for c in cands:
        nd = (re.sub(r"[^a-z0-9]", "", c["name"].lower()), re.sub(r"\s+", " ", c["description"].lower())[:160])
        if c["hash"] in seen_h or nd in seen_nd: continue
        seen_h.add(c["hash"]); seen_nd.add(nd); uniq.append(c)
    tot, devn = collections.Counter(), collections.Counter()
    for c in uniq:
        c["category"], c["tags"] = classify(c["name"], c["description"], c["dir"])
        tot[c["repo"]] += 1; devn[c["repo"]] += c["category"] != "non-dev"
    # index of everything discovered (link-only)
    idx = [{"name": c["name"], "description": c["description"][:300], "category_guess": c["category"], "repo": c["repo"],
            "url": f"https://github.com/{c['repo']}/tree/{c['sha']}/{c['dir']}".rstrip("/"), "stars": c["stars"],
            "license": c["license"]} for c in uniq]
    json.dump(idx, open(os.path.join(ROOT, "index-all.json"), "w"), ensure_ascii=False)
    stats = collections.Counter()
    pool = []
    for c in uniq:
        r = c["repo"].lower(); owner = r.split("/")[0]
        if c["category"] == "non-dev": stats["regex-nondev"] += 1; continue
        if devn[c["repo"]] / tot[c["repo"]] < 0.5: stats["repo-mostly-nondev"] += 1; continue
        if c["license"] not in PERMISSIVE and owner != "anthropics": stats["license-not-open"] += 1; continue
        if len(c["description"]) < 40 or c["bytes"] < 400 or GENERATED.search(c["description"]) or mostly_non_latin(c["description"]):
            stats["low-quality"] += 1; continue
        key = (r, re.sub(r"[^a-z0-9]", "", c["name"].lower().split(":")[-1]))
        c["signals"] = {"stars": c["stars"], "skill_mentions": skill_m[key], "repo_mentions": rep_m[r],
                        "awesome_lists": list_count[r], "official": owner in OFFICIAL}
        c["score"] = round(math.log10(c["stars"] + 1) + 1.5 * min(skill_m[key], 4) + 0.3 * min(rep_m[r], 10) ** 0.5
                           + 0.4 * min(list_count[r], 6) + (1.5 if owner in OFFICIAL else 0) - (1.5 if c["aggregator"] else 0), 3)
        pool.append(c)
    pool.sort(key=lambda c: -c["score"])
    # per-repo cap within the pool so one mega-repo can't dominate review
    cnt, kept = collections.Counter(), []
    for c in pool:
        if cnt[c["repo"]] < a.pool_repo_cap: kept.append(c); cnt[c["repo"]] += 1
    # category-balanced pool: guarantee floor per category, then fill by score
    bycat = collections.defaultdict(list)
    for c in kept: bycat[c["category"]].append(c)
    chosen, ids = [], set()
    for k, lst in bycat.items():
        for c in lst[:a.pool_floor]: chosen.append(c); ids.add(id(c))
    for c in kept:
        if len(chosen) >= a.pool: break
        if id(c) not in ids: chosen.append(c); ids.add(id(c))
    chosen.sort(key=lambda c: -c["score"])
    for i, c in enumerate(chosen): c["id"] = f"s{i:05d}"
    os.makedirs(a.out_dir, exist_ok=True)
    json.dump(chosen, open(os.path.join(a.out_dir, "candidates.json"), "w"), ensure_ascii=False)
    print(json.dumps({"candidates": len(cands), "unique": len(uniq), "eligible": len(pool), "pool": len(chosen),
                      "dropped": stats, "pool_by_regex_cat": collections.Counter(c["category"] for c in chosen)}, indent=1))


# ---------------------------------------------------------------- final
VENDOR = os.path.realpath(os.path.join(ROOT, "vendor"))
def inside_vendor(path):
    return os.path.realpath(path).startswith(VENDOR + os.sep)


def copy_dir(src, dst, root_only=False):
    total = files = 0
    if not inside_vendor(dst): raise ValueError(f"refusing to write outside vendor/: {dst}")
    for base, dirs, fs in os.walk(src):
        if root_only: dirs[:] = []
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(base, d))]
        for f in sorted(fs):
            p = os.path.join(base, f)
            if os.path.islink(p) or SECRET.search(f) or os.path.splitext(f)[1].lower() in BINARY_EXT: continue
            sz = os.path.getsize(p)
            if sz > MAX_FILE or total + sz > MAX_DIR: continue
            q = os.path.join(dst, os.path.relpath(p, src)); os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copyfile(p, q); total += sz; files += 1
    return files


def esc(s): return (s or "").replace("|", "\\|").replace("\n", " ").strip()[:220]


def final(a):
    cands = json.load(open(os.path.join(a.dir, "candidates.json")))
    labels = {}
    for f in sorted(glob.glob(os.path.join(a.dir, "labels", "*.json"))):
        try: labels.update(json.load(open(f)))
        except Exception as e: print("bad label file", f, e, file=sys.stderr)
    missing = [c["id"] for c in cands if c["id"] not in labels]
    print(f"labels={len(labels)} missing={len(missing)}", file=sys.stderr)
    OVERRIDE = {("melonjs/melonJS", "melonjs-testing"): "testing-qa"}  # refuter-reported misfiles
    sel, seen_nr, dropped = [], set(), collections.Counter()
    for c in cands:
        if os.path.basename(c["path"]) != "SKILL.md": dropped["not-SKILL.md"] += 1; continue
        if not c["dir"]: dropped["repo-root-skill"] += 1; continue  # relative refs would break once relocated
        if FIXTURE.search(c["dir"]): dropped["test-fixture"] += 1; continue
        if SOC.search(c["description"]): dropped["soc-forensics"] += 1; continue
        L = labels.get(c["id"])
        if not L or not L.get("is_dev") or (L.get("quality") or 0) < 3 or L.get("category") not in NAMES or L["category"] in ("non-dev", "other-dev"):
            continue
        nr = (c["repo"].lower(), c["name"].lower())
        if nr in seen_nr: dropped["dup-name-in-repo"] += 1; continue
        seen_nr.add(nr)
        c["category"] = OVERRIDE.get((c["repo"], c["name"]), L["category"]); c["quality"] = L["quality"]
        c["tags"] = [t for t in c.get("tags", []) if t != c["category"]]
        sel.append(c)
    print("final-stage drops:", dict(dropped), file=sys.stderr)
    # rank: score + quality; per-repo cap; per-category floor; target size
    for c in sel: c["rank"] = c["score"] + 0.6 * (c["quality"] - 3)
    sel.sort(key=lambda c: -c["rank"])
    cnt, capped = collections.Counter(), []
    for c in sel:
        if cnt[c["repo"]] < a.per_repo_cap: capped.append(c); cnt[c["repo"]] += 1
    bycat = collections.defaultdict(list)
    for c in capped: bycat[c["category"]].append(c)
    out, ids = [], set()
    for k, lst in bycat.items():
        for c in lst[:a.floor]: out.append(c); ids.add(c["id"])
    for c in capped:
        if len(out) >= a.target: break
        if c["id"] not in ids: out.append(c); ids.add(c["id"])
    # vendor: use the commit actually cloned; drop skills that vanished upstream since discovery
    pr = os.path.join(a.dir, "pool_records.json")
    actual = {k: v.get("sha") for k, v in json.load(open(pr)).items()} if os.path.exists(pr) else {}
    def present(c): return os.path.isfile(os.path.join(a.clones, c["repo"].replace("/", "__"), c["path"]))
    gone = [c["id"] for c in out if not present(c)]
    if gone:
        print(f"{len(gone)} skills missing in clones; backfilling", file=sys.stderr)
        out = [c for c in out if present(c)]
        for c in capped:
            if len(out) >= a.target: break
            if c["id"] not in ids and present(c): out.append(c); ids.add(c["id"])
    for c in out: c["sha"] = actual.get(c["repo"]) or c["sha"]
    shutil.rmtree(os.path.join(ROOT, "vendor"), ignore_errors=True)
    catalog = []
    for c in out:
        o, r = c["repo"].split("/", 1)
        vpath = os.path.join("vendor", o, r, c["dir"] or "_root")
        src = os.path.join(a.clones, c["repo"].replace("/", "__"), c["dir"])
        nfiles = copy_dir(src, os.path.join(ROOT, vpath), root_only=(c["dir"] == ""))
        repo_root = os.path.join(a.clones, c["repo"].replace("/", "__"))
        for f in os.listdir(repo_root):
            lp = os.path.join(repo_root, f)
            # lstat, not isfile: a symlinked LICENSE could point at any local file
            if f.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")) and stat.S_ISREG(os.lstat(lp).st_mode):
                d = os.path.join(ROOT, "vendor", o, r, f)
                if inside_vendor(d) and not os.path.exists(d): shutil.copyfile(lp, d)
        catalog.append({"name": c["name"], "description": c["description"], "category": c["category"], "tags": c["tags"],
                        "quality": c["quality"], "score": round(c["rank"], 2), "repo": c["repo"], "path": c["path"],
                        "vendored_path": vpath, "files": nfiles,
                        "source_url": f"https://github.com/{c['repo']}/tree/{c['sha']}/{c['dir']}".rstrip("/"),
                        "commit": c["sha"], "license": c["license"], "stars": c["stars"], "pushed_at": c["pushed_at"],
                        "signals": c["signals"]})
    catalog.sort(key=lambda x: (x["category"], -x["score"]))
    ext = build_external(catalog, a.external)
    json.dump(catalog, open(os.path.join(ROOT, "catalog.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(ext, open(os.path.join(ROOT, "external.json"), "w"), indent=1, ensure_ascii=False)
    write_markdown(catalog, ext)
    report(catalog, ext)


def report(catalog, ext):
    vend = {c["repo"].lower() for c in catalog}
    per = collections.Counter(c["category"] for c in catalog); pere = collections.Counter(e["category"] for e in ext)
    print(json.dumps({"vendored": len(catalog), "external_link_only": len(ext), "total": len(catalog) + len(ext),
                      "vendored_repos": len(vend), "per_category_vendored": per, "per_category_external": pere,
                      "external_sources": collections.Counter(e["source"] for e in ext).most_common(15)}, indent=1))


def skey(name): return re.sub(r"[^a-z0-9]", "", (name or "").lower().split(":")[-1])
def dkey(desc): return re.sub(r"\s+", " ", (desc or "").lower()).strip()[:160]


def build_external(catalog, external_path):
    """Link-only entries: every discovered skill that is not itself vendored (matched per skill, not per repo),
    deduped by URL, by (name, repo), and by (name, description) so mirrored repos collapse."""
    vend_skill = {(c["repo"].lower(), skey(c["name"])) for c in catalog}
    vend_nd = {(skey(c["name"]), dkey(c["description"])) for c in catalog}
    vend_repo = {c["repo"].lower() for c in catalog}
    ext, seen_k, seen_nd = [], set(), set()
    for e in load_jsonl(external_path):
        url = (e.get("url") or "").rstrip("/"); r = norm_repo(e.get("github_url"))
        if not e.get("name") or not re.match(r"^https?://", url): continue
        n, d = skey(e["name"]), dkey(e.get("description"))
        if r and (r, n) in vend_skill and not e.get("_keep"): continue
        if d and (n, d) in vend_nd: continue
        k = (n, r or url.lower())
        if k in seen_k or (d and (n, d) in seen_nd): continue
        seen_k.add(k)
        if d: seen_nd.add((n, d))
        cat, tags = classify(e.get("name", ""), e.get("description") or "")
        if cat == "non-dev" and not e.get("_keep"): continue
        if cat == "non-dev": cat = "agent-tooling"
        gh = e.get("github_url") if re.match(r"^https?://", e.get("github_url") or "") else None
        ext.append({"name": e["name"], "description": e.get("description"), "url": url, "github_url": gh,
                    "author": e.get("author"), "source": e.get("source"), "stars": e.get("stars") if isinstance(e.get("stars"), int) else None,
                    "category": cat, "tags": tags,
                    "status": "no-github-repo" if not r else ("repo-partly-vendored" if r in vend_repo else "github-not-vendored")})
    ext.sort(key=lambda e: (e["category"], e["source"] or "", e["name"].lower()))
    return ext


def rerender(a):
    """Rebuild outputs from the already-vendored tree (no clones needed): re-parse each vendored SKILL.md,
    drop entries that no longer qualify, rebuild external.json, markdown, README."""
    from frontmatter import parse
    catalog = json.load(open(os.path.join(ROOT, "catalog.json"))); kept, dropped = [], collections.Counter()
    for c in catalog:
        if not c["path"].count("/") and os.path.basename(c["path"]) == c["path"]:
            dropped["repo-root-skill"] += 1; shutil.rmtree(os.path.join(ROOT, c["vendored_path"]), ignore_errors=True); continue
        fm = parse(open(os.path.join(ROOT, c["vendored_path"], "SKILL.md"), encoding="utf8", errors="replace").read())
        if isinstance(fm.get("description"), str) and len(fm["description"]) > len(c["description"]):
            c["description"] = fm["description"].strip()[:1500]; dropped["description-refreshed"] += 1
        if SOC.search(c["description"]) or FIXTURE.search(c["vendored_path"]):
            dropped["soc-or-fixture"] += 1; shutil.rmtree(os.path.join(ROOT, c["vendored_path"]), ignore_errors=True); continue
        kept.append(c)
    print("rerender:", dict(dropped), file=sys.stderr)
    ext = build_external(kept, a.external)
    json.dump(kept, open(os.path.join(ROOT, "catalog.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(ext, open(os.path.join(ROOT, "external.json"), "w"), indent=1, ensure_ascii=False)
    write_markdown(kept, ext); report(kept, ext)


def mdurl(u): return "<" + (u or "").replace(">", "%3E").replace(" ", "%20") + ">"


def write_markdown(catalog, ext):
    by, exby = collections.defaultdict(list), collections.defaultdict(list)
    for c in catalog: by[c["category"]].append(c)
    for e in ext: exby[e["category"]].append(e)
    cd = os.path.join(ROOT, "categories"); shutil.rmtree(cd, ignore_errors=True); os.makedirs(cd)
    order = [k for k in NAMES if k not in ("non-dev", "other-dev")]
    for k in order:
        if not by[k] and not exby[k]: continue
        L = [f"# {NAMES[k]}\n", f"{len(by[k])} vendored skills · {len(exby[k])} link-only entries. Vendored skills are ranked by score (see README).\n",
             "## Vendored (in this repo)\n", "| Skill | Description | Source | ★ | License |", "|---|---|---|---|---|"]
        for c in by[k]:
            L.append(f"| [{esc(c['name'])}]({mdurl("../" + c["vendored_path"] + "/" + os.path.basename(c["path"]))}) | {esc(c['description'])} | [{c['repo']}]({mdurl(c['source_url'])}) | {c['stars']} | {c['license'] or '—'} |")
        if exby[k]:
            L += ["\n## Link-only\n", "| Skill | Description | Found on | GitHub |", "|---|---|---|---|"]
            for e in exby[k]:
                gh = f"[repo]({mdurl(e['github_url'])})" if e.get("github_url") else "—"
                L.append(f"| [{esc(e['name'])}]({mdurl(e['url'])}) | {esc(e.get('description'))} | {e.get('source') or ''} | {gh} |")
        open(os.path.join(cd, f"{k}.md"), "w").write("\n".join(L) + "\n")
    rows = "\n".join(f"| [{NAMES[k]}](categories/{k}.md) | {len(by[k])} | {len(exby[k])} |" for k in order if by[k] or exby[k])
    srcs = collections.Counter(e.get("source") or "?" for e in ext)
    lic = collections.Counter(c["license"] or "none" for c in catalog)
    idx_n = len(json.load(open(os.path.join(ROOT, "index-all.json"))))
    # the MCP section is written by hand: carry it over from the current README
    mcp = re.search(r"^## MCP Server\n.*?(?=^## Categories\n)", open(os.path.join(ROOT, "README.md")).read(), re.S | re.M)
    mcp = mcp.group(0) if mcp else ""
    open(os.path.join(ROOT, "README.md"), "w").write(f"""# Dev Skills Collection

**{len(catalog) + len(ext):,} software-development agent skills**, sorted into {len([k for k in order if by[k] or exby[k]])} categories:

- **{len(catalog):,} vendored skills** from {len({c['repo'] for c in catalog}):,} public GitHub repos, in `vendor/`. Each is pinned to a commit, keeps its source repo's LICENSE, and was selected from a ranked pool and reviewed by a model.
- **{len(ext):,} link-only entries** from skill marketplaces, X, LinkedIn, blogs, and awesome lists. These skills either aren't hosted on GitHub or weren't vendored.
- **{idx_n:,} unique skills discovered** across every crawled repo, listed in `index-all.json` (links only, unreviewed).

| Path | What it is |
|---|---|
| `catalog.json` | Vendored skills: name, description, category, tags, quality, score, source URL, commit, license, stars, signals |
| `external.json` | Link-only entries: name, description, url, github_url, source, status |
| `index-all.json` | Every unique SKILL.md found (raw discovery index) |
| `categories/*.md` | Browsable tables per category |
| `index.html` | Filterable browser for the catalog (open locally) |
| `vendor/<owner>/<repo>/<skill>/` | The skill folders themselves |
| `mcp-server/` | MCP server for querying the catalog from AI tools ([setup](#mcp-server)) |
| `scripts/` | The pipeline that built all of this |

{mcp}## Categories

| Category | Vendored | Link-only |
|---|---|---|
{rows}
| **Total** | **{len(catalog):,}** | **{len(ext):,}** |

## How "best" was decided

1. **Discovery.** GitHub repo search across skill-related topics and keywords, every repo linked from 14 major awesome lists, and crawls of skill marketplaces (skills.sh, claude-plugins.dev, skillsmp.com, claudemarketplaces.com, aitmpl.com), X, LinkedIn, and blogs.
2. **Scan and collect.** Every `SKILL.md` in each candidate repo. A skill is kept only if its frontmatter has `name` and a real `description`. Forks and archived repos are dropped.
3. **Dedupe.** By content hash and by name + description. On a tie, a non-aggregator repo wins over a mega-aggregator, then the repo with more stars.
4. **Gates.** Development-only, open license (an SPDX allowlist of OSI and CC licenses, plus WTFPL; `anthropics/*` source-available skills excepted), English description, no template-generated SaaS wrappers.
5. **Score.** log₁₀(repo stars) + marketplace/social mentions of that exact skill + awesome-list presence + official-vendor bonus − aggregator penalty.
6. **Model review.** Each pooled candidate got a dev / not-dev verdict, a category, and a 1–5 quality score. Skills scored under 3 or judged not-dev were dropped.
7. **Balance.** At most 30 skills per repo and a minimum per category, so code review, architecture, and git aren't crowded out.

## Caveats

- **Third-party, untrusted content.** Read a skill, including any scripts it ships, before installing it. Binaries, secrets-like files, files over 500 KB, and anything past 3 MB per skill folder were not vendored, so a few skills may miss assets. Skills whose SKILL.md sits at a repo root were left out (link-only), because relocating them breaks their relative references. A few vendored skills are nested inside another vendored skill's folder.
- **Licenses**: {", ".join(f"{k} ({v})" for k, v in lic.most_common())}. Each repo's LICENSE sits at `vendor/<owner>/<repo>/`, except `anthropics/skills`, which ships a LICENSE.txt inside each skill folder. Its document skills are source-available, not open source.
- Categories come from a model plus keyword rules. In an adversarial audit of a random 100 vendored entries, 3 failed (2 non-dev, 1 misfiled); the 95% interval is 1–8.5%. Test-fixture copies, per-harness duplicates, and SOC/forensics content were removed after that audit.
- Stars and mentions are popularity signals, not proof of quality.

Link-only sources: {", ".join(f"{k} ({v})" for k, v in srcs.most_common(20))}
""")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("select"); s.add_argument("--records", required=True); s.add_argument("--meta", required=True)
    s.add_argument("--external", default=""); s.add_argument("--lists", default=""); s.add_argument("--out-dir", required=True)
    s.add_argument("--pool", type=int, default=3600); s.add_argument("--pool-repo-cap", type=int, default=40); s.add_argument("--pool-floor", type=int, default=90)
    f = sp.add_parser("final"); f.add_argument("--dir", required=True); f.add_argument("--clones", required=True); f.add_argument("--external", default="")
    f.add_argument("--target", type=int, default=2500); f.add_argument("--per-repo-cap", type=int, default=30); f.add_argument("--floor", type=int, default=60)
    r = sp.add_parser("rerender"); r.add_argument("--external", default="")
    a = ap.parse_args()
    {"select": select, "final": final, "rerender": rerender}[a.cmd](a)
