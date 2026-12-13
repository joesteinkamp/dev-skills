# Marketplace discovery summary (2026-12-13)

Output: /tmp/claude-1001/s/120044283679/scratchpad/agents/marketplaces.jsonl (one row per source listing; the same skill can appear under several sources, so dedupe by github_url + name).

| Site | Worked | Entries written | Bulk listing |
|---|---|---|---|
| claude-plugins.dev | yes | 700 (top dev-relevant by installs, of 39,187 total) | JSON API https://claude-plugins.dev/api/skills?limit=100&offset=N (limit capped at 100; has stars, installs, sourceUrl, author). Sitemap https://claude-plugins.dev/sitemap-0.xml |
| skills.sh | yes | ~905 (top 1500 of leaderboard sitemap, dev-keyword filtered; github_url is repo-level owner/repo, stars null) | https://www.skills.sh/sitemap-skills-1.xml and -2.xml (10,000 URLs each, owner/repo/skill, leaderboard order); no JSON API found |
| skillsmp.com | homepage 403, sitemaps and API work | 1171 (dev topic queries) | API https://skillsmp.com/api/v1/skills/search?q=...&limit<=50&page=N (no auth needed, returns githubUrl, stars); sitemaps under https://skillsmp.com/sitemaps/ (skills-popular.xml 8,314 URLs) |
| claudemarketplaces.com | yes | 287 (top 900 skill pages, non-dev categories dropped; stars are repo stars) | https://claudemarketplaces.com/sitemaps/skills-0.xml (3,024 skill URLs), plugins-0.xml (73), mcp-0.xml |
| aitmpl.com | yes | 1719 (all skills, agents, commands; github_url is the path in davila7/claude-code-templates) | https://www.aitmpl.com/api/v1/catalog.json (2136 components incl. mcps, hooks, settings, loops, mods); llms.txt, openapi.json |
| agent-skills.md | sitemap works | 0 (not harvested) | https://agent-skills.md/sitemap.xml, 4,783 URLs owner/repo/skill |
| skills.lc | sitemap works | 0 | https://skills.lc/sitemap.xml -> /api/sitemap/skills/N |
| skillsdirectory.com | sitemap works | 0 | https://www.skillsdirectory.com/sitemap.xml |
| skillhub.club | homepage 200, sitemap fetch failed | 0 | https://www.skillhub.club/sitemap.xml (unreachable) |
| agentskills.io | yes, but it is the spec site, not a directory | 0 | n/a |
| cursor.directory | blocked (429 Vercel checkpoint) | 0 | n/a |
| mcpmarket.com | blocked (403) | 0 | n/a |
| smithery.ai/skills | 404 | 0 | n/a |

Caveats: category_hint is a keyword guess; skills.sh and claudemarketplaces github_url is repo-level (skill subpath not given); skills.sh descriptions are truncated meta descriptions. Dev filtering is keyword-based and loose, so expect some non-dev rows.
