# Dev Skills Collection

**5,679 software-development agent skills**, sorted into 20 categories:

- **1,857 vendored skills** from 228 public GitHub repos, in `vendor/`. Each is pinned to a commit, keeps its source repo's LICENSE, and was selected from a ranked pool and reviewed by a model.
- **3,822 link-only entries** from skill marketplaces, X, LinkedIn, blogs, and awesome lists. These skills either aren't hosted on GitHub or weren't vendored.
- **45,528 unique skills discovered** across every crawled repo, listed in `index-all.json` (links only, unreviewed).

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

## MCP Server

An [MCP](https://modelcontextprotocol.io/) server lets AI tools search, read and analyze the catalog directly. Ask things like:

- "Find the best skills for reviewing pull requests, and compare the top three."
- "Which repos have the most high-quality testing skills?"
- "Read the top Postgres migration skill and use its approach for my schema change."
- "Suggest skills I can use live for reviewing pull requests, and wait for me to confirm before staging one."
- "Where is the catalog thin? Break it down by category and quality."

### Setup

**Claude Code:**

```bash
claude mcp add dev-skills --scope user -- npx --yes dev-skills-mcp@latest
```

**OpenAI Codex CLI:**

```bash
codex mcp add dev-skills -- npx --yes dev-skills-mcp@latest
```

**Claude Desktop, Cursor, Windsurf, or any other MCP client**, in its MCP config file:

```json
{
  "mcpServers": {
    "dev-skills": {
      "command": "npx",
      "args": ["--yes", "dev-skills-mcp@latest"]
    }
  }
}
```

**From a clone**, without npm's published package:

```bash
cd mcp-server && npm install && npm run build
claude mcp add dev-skills --scope user -- node "$PWD/dist/index.js"
```

### Tools

| Tool | Description |
|---|---|
| `list_categories` | Categories with skill counts. Start here. |
| `search_skills` | Search by text, category, tag, source repo, license, quality or stars, with sorting and paging. |
| `get_skill` | One skill's metadata, `SKILL.md` and, if vendored, its file list. |
| `read_skill_file` | A reference, template or script that a skill ships. |
| `analyze_skills` | Counts, quality and stars grouped by category, repo, license, quality, tag, tier, listing site or status, for the whole catalog or any filtered slice. |
| `suggest_skills` | Recommend pinned vendored skills for a live task, with license, quality, and script/binary/reference inventory so the user can confirm before loading or staging. |
| `stage_skill` | Copy a confirmed vendored skill (including scripts and any bundled assets) into an auto-cleaned temporary directory. Requires `user_confirmed=true`. |
| `cleanup_staged_skills` | Delete one or all temporarily staged skill directories created during the session. |

Search and analysis cover the vendored and link-only skills by default. Pass `include_long_tail=true` to add everything in `index-all.json`, which is unreviewed and includes non-development skills. `suggest_skills` recommends pinned vendored skills with their license, quality, and file and script inventory for explicit user confirmation. `stage_skill` requires `user_confirmed=true` and writes only to an auto-cleaned temporary directory. The server never executes scripts or permanently installs skills.

## Categories

| Category | Vendored | Link-only |
|---|---|---|
| [Code Review & Pull Requests](categories/code-review-prs.md) | 100 | 159 |
| [Git & Version Control](categories/git-version-control.md) | 40 | 176 |
| [Testing & QA](categories/testing-qa.md) | 119 | 435 |
| [Debugging & Troubleshooting](categories/debugging.md) | 46 | 124 |
| [Refactoring & Code Quality](categories/refactoring-quality.md) | 55 | 105 |
| [Architecture & System Design](categories/architecture-design.md) | 49 | 95 |
| [Planning, Specs & Project Management](categories/planning-specs.md) | 89 | 148 |
| [CI/CD & DevOps](categories/ci-cd-devops.md) | 70 | 134 |
| [Cloud & Infrastructure](categories/cloud-infra.md) | 104 | 347 |
| [Security](categories/security.md) | 178 | 221 |
| [Documentation & Technical Writing](categories/documentation.md) | 66 | 177 |
| [Data, Databases & Analytics](categories/data-databases.md) | 124 | 292 |
| [APIs & Backend](categories/api-backend.md) | 47 | 245 |
| [Frontend & UI](categories/frontend-ui.md) | 150 | 333 |
| [Mobile Development](categories/mobile.md) | 72 | 125 |
| [Performance & Optimization](categories/performance.md) | 47 | 137 |
| [AI, ML & LLM Engineering](categories/ai-ml-llm.md) | 134 | 178 |
| [Agent Tooling, MCP & Skills](categories/agent-tooling.md) | 246 | 198 |
| [Language & Framework Expertise](categories/languages-frameworks.md) | 83 | 71 |
| [Coding & Implementation](categories/coding-implementation.md) | 38 | 122 |
| **Total** | **1,857** | **3,822** |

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
- **Licenses**: MIT (1293), Apache-2.0 (451), GPL-3.0 (31), CC-BY-SA-4.0 (30), AGPL-3.0 (25), MPL-2.0 (18), none (6), CC-BY-4.0 (2), MIT-0 (1). Each repo's LICENSE sits at `vendor/<owner>/<repo>/`, except `anthropics/skills`, which ships a LICENSE.txt inside each skill folder. Its document skills are source-available, not open source.
- Categories come from a model plus keyword rules. In an adversarial audit of a random 100 vendored entries, 3 failed (2 non-dev, 1 misfiled); the 95% interval is 1–8.5%. Test-fixture copies, per-harness duplicates, and SOC/forensics content were removed after that audit.
- Stars and mentions are popularity signals, not proof of quality.

Link-only sources: github.com (1068), aitmpl.com (1063), skillsmp.com (728), claude-plugins.dev (432), skills.sh (337), x.com (100), claudemarketplaces.com (55), vercel.com (12), linkedin.com (11), snyk.io (4), tessl.io (4), firecrawl.dev (3), composio.dev (2), analyticsvidhya.com (1), taskade.com (1), raw.githubusercontent.com (1)
