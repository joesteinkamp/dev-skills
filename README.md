# Dev Skills Collection

**4,240 software-development agent skills**, sorted into 20 categories:

- **1,879 vendored skills** from 239 public GitHub repos, in `vendor/`. Each is pinned to a commit, keeps its source repo's LICENSE, and was selected from a ranked pool and reviewed by a model.
- **2,361 link-only entries** from skill marketplaces, X, LinkedIn, blogs, and awesome lists. These skills either aren't hosted on GitHub or weren't vendored.
- **45,528 unique skills discovered** across every crawled repo, listed in `index-all.json` (links only, unreviewed).

| Path | What it is |
|---|---|
| `catalog.json` | Vendored skills: name, description, category, tags, quality, score, source URL, commit, license, stars, signals |
| `external.json` | Link-only entries: name, description, url, github_url, source, status |
| `index-all.json` | Every unique SKILL.md found (raw discovery index) |
| `categories/*.md` | Browsable tables per category |
| `index.html` | Filterable browser for the catalog (open locally) |
| `vendor/<owner>/<repo>/<skill>/` | The skill folders themselves |
| `scripts/` | The pipeline that built all of this |

## Categories

| Category | Vendored | Link-only |
|---|---|---|
| [Code Review & Pull Requests](categories/code-review-prs.md) | 100 | 125 |
| [Git & Version Control](categories/git-version-control.md) | 40 | 105 |
| [Testing & QA](categories/testing-qa.md) | 120 | 297 |
| [Debugging & Troubleshooting](categories/debugging.md) | 46 | 80 |
| [Refactoring & Code Quality](categories/refactoring-quality.md) | 55 | 62 |
| [Architecture & System Design](categories/architecture-design.md) | 50 | 35 |
| [Planning, Specs & Project Management](categories/planning-specs.md) | 89 | 83 |
| [CI/CD & DevOps](categories/ci-cd-devops.md) | 70 | 65 |
| [Cloud & Infrastructure](categories/cloud-infra.md) | 104 | 231 |
| [Security](categories/security.md) | 186 | 103 |
| [Documentation & Technical Writing](categories/documentation.md) | 66 | 129 |
| [Data, Databases & Analytics](categories/data-databases.md) | 124 | 189 |
| [APIs & Backend](categories/api-backend.md) | 47 | 137 |
| [Frontend & UI](categories/frontend-ui.md) | 153 | 241 |
| [Mobile Development](categories/mobile.md) | 73 | 100 |
| [Performance & Optimization](categories/performance.md) | 48 | 39 |
| [AI, ML & LLM Engineering](categories/ai-ml-llm.md) | 134 | 119 |
| [Agent Tooling, MCP & Skills](categories/agent-tooling.md) | 253 | 138 |
| [Language & Framework Expertise](categories/languages-frameworks.md) | 83 | 28 |
| [Coding & Implementation](categories/coding-implementation.md) | 38 | 55 |
| **Total** | **1,879** | **2,361** |

## How "best" was decided

1. **Discovery.** GitHub repo search across skill-related topics and keywords, every repo linked from 14 major awesome lists, and crawls of skill marketplaces (skills.sh, claude-plugins.dev, skillsmp.com, claudemarketplaces.com, aitmpl.com), X, LinkedIn, and blogs.
2. **Scan and collect.** Every `SKILL.md` in each candidate repo. A skill is kept only if its frontmatter has `name` and a real `description`. Forks and archived repos are dropped.
3. **Dedupe.** By content hash and by name + description. Mega-aggregators lose ties to the original author's repo.
4. **Gates.** Development-only, open license (OSI or CC; `anthropics/*` source-available skills excepted), English description, no template-generated SaaS wrappers.
5. **Score.** log₁₀(repo stars) + marketplace/social mentions of that exact skill + awesome-list presence + official-vendor bonus − aggregator penalty.
6. **Model review.** Each pooled candidate got a dev / not-dev verdict, a category, and a 1–5 quality score. Skills scored under 3 or judged not-dev were dropped.
7. **Balance.** At most 30 skills per repo and a minimum per category, so code review, architecture, and git aren't crowded out.

## Caveats

- **Third-party, untrusted content.** Read a skill, including any scripts it ships, before installing it. Binaries, secrets-like files, and files over 500 KB were not vendored, so a few skills may miss assets.
- **Licenses**: MIT (1307), Apache-2.0 (459), GPL-3.0 (31), CC-BY-SA-4.0 (30), AGPL-3.0 (25), MPL-2.0 (18), none (6), CC-BY-4.0 (2). Each repo's LICENSE sits at `vendor/<owner>/<repo>/`, except `anthropics/skills`, which ships a LICENSE.txt inside each skill folder. Its document skills are source-available, not open source.
- Categories come from a model plus keyword rules. In an adversarial audit of a random 100 vendored entries, 3 failed (2 non-dev, 1 misfiled); the 95% interval is 1–8.5%. Test-fixture copies, per-harness duplicates, and SOC/forensics content were removed after that audit.
- Stars and mentions are popularity signals, not proof of quality.

Link-only sources: github.com (865), skillsmp.com (595), claude-plugins.dev (370), skills.sh (338), x.com (78), aitmpl.com (44), claudemarketplaces.com (40), vercel.com (12), linkedin.com (10), snyk.io (3), tessl.io (2), firecrawl.dev (2), taskade.com (1), raw.githubusercontent.com (1)
