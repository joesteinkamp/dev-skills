"""Keyword taxonomy: primary category + tags. Order matters (first strong match wins via score)."""
import re
TAXONOMY = [
 ("code-review-prs", "Code Review & Pull Requests", r"code.?review|review(ing)? (code|changes|diff)|pull.?request|\bprs?\b|merge request|reviewer|diff review|pr.?description|changelog review"),
 ("git-version-control", "Git & Version Control", r"\bgit\b|commit|branch|rebase|worktree|github|gitlab|conventional commits|version control|cherry.?pick|monorepo"),
 ("testing-qa", "Testing & QA", r"\btests?\b|testing|\btdd\b|unit test|e2e|end.to.end|playwright|cypress|jest|vitest|pytest|coverage|qa\b|quality assurance|test.driven|mutation|fixtures?|mock"),
 ("debugging", "Debugging & Troubleshooting", r"debug|troubleshoot|root.?cause|bug|stack ?trace|error (analysis|handling)|diagnos|crash|incident|postmortem|log analysis"),
 ("refactoring-quality", "Refactoring & Code Quality", r"refactor|clean code|code quality|lint|technical debt|tech debt|code smell|simplif|dead code|formatting|style guide|best practices|solid principles|maintainab"),
 ("architecture-design", "Architecture & System Design", r"architect|system design|design pattern|domain.driven|\bddd\b|microservice|event.driven|\badr\b|scalab|distributed system|c4 model|hexagonal|technical design|rfc|design doc"),
 ("planning-specs", "Planning, Specs & Project Management", r"\bplan(ning)?\b|spec(ification)?s?\b|requirements|\bprd\b|user stor|roadmap|brainstorm|backlog|jira|linear\b|task breakdown|estimate|sprint|product manag|kanban"),
 ("ci-cd-devops", "CI/CD & DevOps", r"ci/cd|\bci\b|continuous (integration|delivery|deploy)|github actions|pipeline|deploy|devops|release|jenkins|argo|gitops|build system|docker|container"),
 ("cloud-infra", "Cloud & Infrastructure", r"\baws\b|azure|gcp|google cloud|cloudflare|vercel|netlify|kubernetes|\bk8s\b|helm|terraform|pulumi|infrastructure|serverless|lambda|cloud|ansible|nginx|linux|sre\b|observability|monitoring|prometheus|grafana|datadog|sentry"),
 ("security", "Security", r"secur|vulnerab|pentest|penetration|owasp|\bcve\b|threat model|auth(n|z|entication|orization)|secrets?|exploit|malware|fuzz|semgrep|codeql|sast|dast|crypto(graphy)?|compliance|audit"),
 ("documentation", "Documentation & Technical Writing", r"document|docs\b|readme|docstring|jsdoc|api docs|technical writ|tutorial|changelog|wiki|mermaid|diagram"),
 ("data-databases", "Data, Databases & Analytics", r"\bsql\b|database|postgres|mysql|sqlite|mongo|redis|supabase|prisma|drizzle|orm\b|migration|schema|data pipeline|etl|dbt|spark|pandas|analytics|data engineer|bigquery|snowflake|clickhouse|vector (db|store)"),
 ("api-backend", "APIs & Backend", r"\bapi\b|rest(ful)?|graphql|grpc|backend|server|endpoint|fastapi|django|flask|express|nestjs|rails|laravel|spring|node\.?js|\bgo(lang)?\b|rust|webhook|openapi|microservice"),
 ("frontend-ui", "Frontend & UI", r"frontend|front.end|\bui\b|\bux\b|react|next\.?js|vue|svelte|angular|tailwind|css|html|component|design system|shadcn|accessib|a11y|figma|web design|landing page|animation|three\.js|canvas"),
 ("mobile", "Mobile Development", r"mobile|ios\b|android|swift(ui)?|kotlin|flutter|react native|expo\b|xcode|jetpack"),
 ("performance", "Performance & Optimization", r"performance|optimi[sz]|profil|latency|benchmark|caching|memory leak|bundle size|web vitals|lighthouse"),
 ("ai-ml-llm", "AI, ML & LLM Engineering", r"\bllm\b|machine learning|\bml\b|model training|fine.tun|prompt engineer|\brag\b|embedding|openai|anthropic|claude api|hugging ?face|pytorch|tensorflow|langchain|langgraph|evals?\b|inference|transformers"),
 ("agent-tooling", "Agent Tooling, MCP & Skills", r"mcp\b|model context protocol|subagents?\b|sub-agents?\b|multi-agent|agentic (coding|workflow|engineer)|coding agents?\b|claude code|claude\.md|agents\.md|codex\b|cursor (rules|ide)|gemini cli|opencode|slash commands?\b|skill\.md|(creat|writ|author|build)\w* (a |new )?skills?\b|skill (creat|author|develop|eval)|hooks?\b.*(claude|agent)|context engineer|agent (orchestrat|harness|workflow|team|memory|config)|prompt engineer"),
 ("languages-frameworks", "Language & Framework Expertise", r"python|typescript|javascript|\bjava\b|c\+\+|c#|\.net|ruby|php|elixir|haskell|scala|zig|wasm|webassembly|framework|library"),
 ("coding-implementation", "Coding & Implementation", r"code\b|codebase|coding\b|implement|programm|software (develop|engineer)|developers?\b|scaffold|boilerplate|code ?gen|cli\b|scripts?\b|shell\b|bash\b|regex"),
]
NONDEV = r"marketing|\bseo\b|social media|copywrit|sales\b|finance|financial|invest|trading|stock|accounting|tax\b|legal|lawyer|contract review|medical|health|clinical|fitness|recipe|cooking|travel|real estate|\bhr\b|recruit|resume|cover letter|email (campaign|marketing)|newsletter|tiktok|instagram|youtube|podcast|music|video edit|image gen|novel|fiction|story|poetry|screenplay|short drama|astrology|tarot|journal(ing)?\b|academic paper|thesis|meditation|crypto(currency)? trad"
_C = [(k, n, re.compile(r"(?<![a-z0-9])(?:" + p + ")", re.I)) for k, n, p in TAXONOMY]
_N = re.compile(r"(?<![a-z0-9])(?:" + NONDEV + ")", re.I)
NAMES = {k: n for k, n, _ in TAXONOMY}; NAMES["other-dev"] = "Other Development"; NAMES["non-dev"] = "Non-Development (not counted)"
def classify(name, desc, path=""):
    name_t = f"{name} {path}".replace("-", " ").replace("_", " ")
    text = f"{name_t} {desc}"
    scores = {}
    for k, _, rx in _C:
        s = 3 * len(rx.findall(name_t)) + len(rx.findall(desc or ""))
        if s: scores[k] = s
    nd = len(_N.findall(text))
    devscore = sum(v for k, v in scores.items() if k not in ("agent-tooling",))
    if nd and nd * 2 >= devscore: return "non-dev", ["non-dev"]
    if devscore < 2 and "agent-tooling" not in scores: return "non-dev", ["weak-signal"]
    if not scores: return "non-dev", ["unclassified"]
    # agent-tooling and coding are generic: demote unless nothing else
    pri = sorted(scores.items(), key=lambda kv: (-(kv[1] * (0.4 if kv[0] in ("agent-tooling", "coding-implementation", "languages-frameworks") else 1)), [k for k, _, _ in TAXONOMY].index(kv[0])))
    return pri[0][0], [k for k, _ in pri[1:4]]
