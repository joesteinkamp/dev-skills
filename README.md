# Dev Skills Collection

A curated, categorized collection of **16,617 software-development agent skills**: 15,146 vendored from public GitHub repos (SKILL.md format) and 1,471 link-only entries from marketplaces, social posts, and the web.

- `vendor/<owner>/<repo>/<skill>/`: vendored skill folders, copied verbatim at a pinned commit, with the source repo's LICENSE file beside them
- `catalog.json`: vendored skills (name, description, category, tags, source URL, commit, license, stars)
- `external.json`: link-only entries (name, description, url, github_url, source)
- `categories/*.md`: browsable tables per category
- `scripts/`: the pipeline that built this (discover, scan, collect, build)

## Categories

| Category | Vendored | Link-only |
|---|---|---|
| [Code Review & Pull Requests](categories/code-review-prs.md) | 517 | 106 |
| [Git & Version Control](categories/git-version-control.md) | 481 | 45 |
| [Testing & QA](categories/testing-qa.md) | 1256 | 248 |
| [Debugging & Troubleshooting](categories/debugging.md) | 772 | 66 |
| [Refactoring & Code Quality](categories/refactoring-quality.md) | 300 | 34 |
| [Architecture & System Design](categories/architecture-design.md) | 379 | 28 |
| [Planning, Specs & Project Management](categories/planning-specs.md) | 1036 | 48 |
| [CI/CD & DevOps](categories/ci-cd-devops.md) | 829 | 44 |
| [Cloud & Infrastructure](categories/cloud-infra.md) | 1146 | 56 |
| [Security](categories/security.md) | 1097 | 57 |
| [Documentation & Technical Writing](categories/documentation.md) | 758 | 116 |
| [Data, Databases & Analytics](categories/data-databases.md) | 765 | 147 |
| [APIs & Backend](categories/api-backend.md) | 1158 | 82 |
| [Frontend & UI](categories/frontend-ui.md) | 1199 | 155 |
| [Mobile Development](categories/mobile.md) | 291 | 53 |
| [Performance & Optimization](categories/performance.md) | 598 | 29 |
| [AI, ML & LLM Engineering](categories/ai-ml-llm.md) | 652 | 55 |
| [Agent Tooling, MCP & Skills](categories/agent-tooling.md) | 862 | 46 |
| [Language & Framework Expertise](categories/languages-frameworks.md) | 456 | 19 |
| [Coding & Implementation](categories/coding-implementation.md) | 594 | 37 |
| **Total** | **15,146** | **1,471** |

## How this was built

1. Discovery: GitHub repo search (skill-related topics and keywords), every repo linked from the major awesome lists, and research on skill marketplaces, X, LinkedIn, Reddit, HN, and blogs.
2. Scan: the git trees API lists every `SKILL.md` in each candidate repo. Forks and archived repos are dropped.
3. Collect: a shallow sparse clone of only the skill directories. A skill is kept only when its frontmatter has `name` and `description`.
4. Dedupe: by normalized SKILL.md content hash and by name+description. The copy from the highest-starred repo wins.
5. Classify: keyword rules on name, path, and description give one primary category plus tags. Non-development skills (marketing, finance, media, etc.) are excluded.
6. "Best" is approximated by source-repo stars plus presence in curated lists. It is not a hand review.

## Caveats

- **Licenses vary per source repo.** See the `license` field and each repo's LICENSE file. Repos with no license (`null`) grant no redistribution rights: keep this collection private, or drop those entries before publishing it.
- Vendored skills are **untrusted third-party content**. Read a skill, including any scripts it ships, before installing it into an agent.
- Classification is automatic and keyword-based. Expect some miscategorized entries.

Link-only sources: skillsmp.com (626), claude-plugins.dev (357), skills.sh (346), claudemarketplaces.com (68), aitmpl.com (43), x.com (12), linkedin.com (8), github.com (5), tessl.io (2), vercel.com (1), taskade.com (1), snyk.io (1), raw.githubusercontent.com (1)
