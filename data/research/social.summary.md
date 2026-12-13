# Social/web skill discovery summary (2026-12-13)

Sources that worked: WebSearch (returns mostly blogs/GitHub/aggregators; site:x.com, site:reddit.com, site:linkedin.com, site:news.ycombinator.com returned almost no real post pages), plus curl of blog roundups (taskade, snyk, firecrawl, composio, analyticsvidhya, fast.io, simonwillison.net/tags/skills) and Vercel's official skills docs page.
Sources that did not work: X, LinkedIn (profile stubs only), Reddit threads (none surfaced; one secondhand mention of r/PromptEngineering and a Reddit-linked kid-sid/claude-spellbook).

Entries in social.jsonl: ~2000. Breakdown: ~28 Vercel official skills (vercel.com/docs/agent-resources/skills); ~1900 individual entries parsed from awesome lists (VoltAgent, travisvn, heilcheng, kodustech) - NOTE these are GitHub README lists, so source=github.com, and many VoltAgent entries have github_url null because they link to officialskills.sh, not a repo; ~60 collection entries (is_collection=true) harvested from blog roundups and search results.
Caveat: list-derived entries are not independently verified beyond the list text; the 'posit skills' repo path is unknown (github_url null).

Notable collections: anthropics/skills, obra/superpowers, forrestchang/andrej-karpathy-skills, garrytan/gstack, gsd-build/get-shit-done, mattpocock/skills, trailofbits/skills, vercel-labs/agent-skills, addyosmani/agent-skills, alirezarezvani/claude-skills, sickn33/antigravity-awesome-skills, daymade/claude-code-skills, hashicorp/agent-skills, snyk/studio-recipes, tobihagemann/turbo, Jeffallan/claude-skills.

Marketplaces/directories discovered (for the marketplaces agent): skills.sh, officialskills.sh, mcpmarket.com/tools/skills/official, mcpservers.org/agent-skills/official, skillsmp.com, claudskills.com, claudeskills.info, claude-plugins.dev/skills, tessl.io/registry/skills, fast.io awesome directory, askill.sh, lib-os.vercel.app, agentskills.io (spec), awesome.ecosyste.ms, libhunt.com/topic/claude-code-skills, Product Hunt Claude Skills Hub.
Official vendor skill sets seen via VoltAgent list: Stripe, Supabase, Cloudflare, Sentry, Expo, Hugging Face, Trail of Bits, Netlify, Neon, MongoDB, Firebase, Datadog, Auth0, Microsoft, Google, OpenAI, HashiCorp, ClickHouse, Redis, etc.

## Pass 2: X + LinkedIn (lead-requested)
- WebSearch with allowed_domains x.com/linkedin.com in extended mode returned real posts. About 12 queries run (not 15 per domain). Reddit not attempted.
- curl of the two X articles (pifagor_dao Top 100, zodchiii Top 50) returned full HTML containing GitHub links: 108 and 77 unique repos. Added ~110 from pifagor (all) and 21 curated dev/skill-relevant ones from zodchiii; descriptions for these are generic ("listed in ...") since not extracted per repo.
- Garry Tan LinkedIn post and Mark Rhinkle LinkedIn post: pages load but expose no repo links; recorded gstack via X search snippets and Rhinkle-post-derived repos from search snippets only. Other listed X posts (zodchiii, eng_khairallah, VaibhavSisinty) not parsed beyond titles; Vaibhav/Khairallah lists NOT harvested (follow-up candidate).
- Added ~145 entries with source x.com / linkedin.com, including: phuryn/product-engineering, MengTo/Skills, openai/skills, ComposioHQ/awesome-codex-skills, Claude-BugHunter, NVIDIA/SkillSpector, docker/skills, Nutlope/hallmark, K-Dense-AI/claude-scientific-skills.
- Unverified: repos taken from search-snippet summaries were not opened. OpenSkills and Microsoft dataverse-business-skills have github_url null (repo not confirmed).
- Other X roundup articles found, not harvested: x.com/undefinedKi/article/2070852381164630023, x.com/0x_kaize/article/2048059417661174052, x.com/thegreatest_sv/article/2052035306094817436, x.com/bibryam/article/2066652088029852098, x.com/VK_ROXy/article/2080586827241595163, x.com/PrajwalTomar_/article/2074095215422705805, x.com/aronhouyu/article/2063561548145275255.
