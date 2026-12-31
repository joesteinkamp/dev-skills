# STATE: dev-skills collection run (paused 2026-12-13, usage limit)

Goal: 1,000+ of the best software-development agent skills. Vendor those in public GitHub repos; keep the rest link-only; categorize everything.

## Done
- Pipeline scripts in `scripts/`:
  - `discover_repos.py` / `harvest_lists.py` / `repo_meta.py`: discovery
  - `scan_trees.py` (API) and `scan_git.py` (API-free; use this one)
  - `collect.py`: sparse clone and frontmatter parse
  - `build.py select|final`: scoring, LLM-label merge, vendoring, catalogs
  - `gen_html.py`: index.html browser
- Discovery snapshot in `data/discovery/*.json.gz`:
  - meta_all: 15k repos
  - scan*: SKILL.md paths
  - records_all: 1,500 repos, ~66k parsed skills, 45k unique
- Research in `data/research/*.jsonl`: ~7k marketplace, social, X, and LinkedIn entries (marketplaces, social, lead), plus their summaries
- First trial build: 15,146 dev skills (1.4 GB). Rejected as too large and noisy for a "best of", and deleted.

## Remaining (in order)
1. gunzip `data/discovery/*` into a scratch dir. Merge `records5.json` (partial, cut off by disk-full) into records_all. Optionally resume `collect.py scan5_sel.json`. Watch disk: clones reached 27 GB. Collect only repos ≥100★ or ones agents referenced, then delete the clones after the final build.
2. `build.py select --records ... --meta meta_all.json --external data/research/*.jsonl --lists list_links.json --out-dir D` writes about 3,600 candidates.
3. LLM review: split candidates.json across about 6 sonnet subagents. Each writes `D/labels/<n>.json` = `{id: {is_dev, category, quality 1-5}}`. Categories are the keys in `scripts/classify.py`.
4. `build.py final --dir D --clones C --external ...` vendors about 2,500. It needs clones only for the selected repos.
5. `gen_html.py`. Refuter check: a random 100 from catalog.json, with ≤5 non-dev or misfiled. Then commit and propose the Change Log entry. Don't push.

## Gotchas
- The GitHub REST trees API hit secondary rate limits. Use `scan_git.py`, which works through git clones.
- The `pkill -f` pattern matched its own shell. Kill by PID.
- Disk filled at 27 GB of clones, so keep clones sparse and delete them after vendoring.

## Completed 2026-12-13 (resumed run)
- Select → 3,600-candidate pool → model review by 6 sonnet reviewers → final build: 1,879 vendored skills from 239 repos, plus 2,361 link-only entries, in 20 categories.
- Refuter audit, random 100 vendored entries: 3 clear failures (95% CI 1–8.5%). The fixes it led to: test-fixture copies, per-harness duplicates, SOC/forensics content, and non-`SKILL.md` folders are now dropped; melonjs-testing moved to testing-qa; README license note corrected.
- Known residue: 857 link-only URLs point at awesome-list pages rather than skill pages. 63 entries have no extracted description.

## Pre-PR review fixes (2026-12-13)
- build.py:
  - won't follow a symlinked LICENSE/NOTICE
  - writes are confined to vendor/
  - duplicate check runs after the label check
  - root-level skills are excluded, since their relative refs break once relocated
  - link-only entries are matched per skill, not per repo, and deduped by name+description and against the catalog
  - markdown link targets are escaped
  - new `rerender` subcommand rebuilds outputs from vendor/ without clones
- frontmatter.py folds multi-line plain and quoted scalars.
- gen_html.py: scheme allowlist on hrefs, escaped stars, `<` escaped in the embedded JSON.
- Result: 1,857 vendored (228 repos) plus 3,822 link-only = 5,679.

## MCP server (2026-12-31)
- `mcp-server/` (npm name `dev-skills-mcp`) reads `catalog.json`, `external.json`, `index-all.json` and `vendor/` from `main` on GitHub, so moving those files or renaming their fields breaks published clients.
- New categories in `scripts/classify.py` go in `mcp-server/src/types.ts` too.
