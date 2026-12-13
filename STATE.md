# STATE — dev-skills collection run

Goal: collect 1,000+ of the best software-development agent skills. Vendor those that live in public GitHub repos; keep the rest as link-only entries. Categorize everything.

## Pipeline (scripts/)
1. `discover_repos.py`: GitHub repo search (topics and keywords), producing data/repos_search.json
2. `harvest_lists.py` + `repo_meta.py`: GitHub links from the awesome lists, plus their metadata (GraphQL)
3. `scan_trees.py`: SKILL.md paths per repo (trees API)
4. `collect.py`: sparse clones and frontmatter parsing, producing records.json
5. `build.py`: dedupe, classify, vendor/, catalog.json, external.json, categories/*.md, README.md

Scratch data lives at /tmp/claude-1001/s/120044283679/scratchpad/data (not durable; re-run the scripts to rebuild).
Agent research output: scratchpad/agents/{marketplaces,social}.jsonl

## Status
- [x] repo init, branch ai/claude-collect
- [ ] discovery and scan
- [ ] collect and vendor
- [ ] external (link-only) merge
- [ ] final verification (counts printed)
