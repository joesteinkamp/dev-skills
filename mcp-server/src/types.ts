// Category keys and labels. Mirrors TAXONOMY in scripts/classify.py; test/server.test.mjs fails if they drift.
export const CATEGORIES = {
  "code-review-prs": "Code Review & Pull Requests",
  "git-version-control": "Git & Version Control",
  "testing-qa": "Testing & QA",
  debugging: "Debugging & Troubleshooting",
  "refactoring-quality": "Refactoring & Code Quality",
  "architecture-design": "Architecture & System Design",
  "planning-specs": "Planning, Specs & Project Management",
  "ci-cd-devops": "CI/CD & DevOps",
  "cloud-infra": "Cloud & Infrastructure",
  security: "Security",
  documentation: "Documentation & Technical Writing",
  "data-databases": "Data, Databases & Analytics",
  "api-backend": "APIs & Backend",
  "frontend-ui": "Frontend & UI",
  mobile: "Mobile Development",
  performance: "Performance & Optimization",
  "ai-ml-llm": "AI, ML & LLM Engineering",
  "agent-tooling": "Agent Tooling, MCP & Skills",
  "languages-frameworks": "Language & Framework Expertise",
  "coding-implementation": "Coding & Implementation",
  "non-dev": "Non-development or unclassified (long tail only)",
} as const;

export type Category = keyof typeof CATEGORIES;
export const CATEGORY_KEYS = Object.keys(CATEGORIES) as [Category, ...Category[]];

// Rows as they appear in the published JSON files.
export interface CatalogRow {
  name: string;
  description: string;
  category: Category;
  tags: Category[];
  quality: number;
  score: number;
  repo: string;
  path: string; // of SKILL.md, from the repo root
  vendored_path: string;
  source_url: string;
  commit: string;
  license: string | null;
  stars: number;
  signals: { skill_mentions: number; repo_mentions: number; awesome_lists: number; official: boolean };
}

export interface ExternalRow {
  name: string;
  description: string | null;
  url: string;
  github_url: string | null;
  author: string | null;
  source: string;
  stars: number | null;
  category: Category;
  tags: Category[];
  status: string;
}

export interface IndexRow {
  name: string;
  description: string;
  category_guess: Category;
  repo: string;
  url: string;
  stars: number;
  license: string | null;
}

// Where a skill lives on GitHub. folder is null when the catalog only knows the repo.
export interface GitHubLocation {
  repo: string;
  ref: string;
  folder: string | null;
  doc: string; // SKILL.md, or another Markdown file for agents and commands
}

/** The one shape every tool works with, built from any of the three files. */
export interface Skill {
  id: string;
  name: string;
  description: string;
  category: Category;
  tags: Category[];
  tier: "vendored" | "link-only" | "long-tail";
  source_url: string;
  listed_on: string; // site the entry came from
  github: GitHubLocation | null;
  quality: number | null; // 1-5, vendored skills only
  score: number; // the catalog's ranking score, or log10(stars) where it has none
  stars: number | null;
  license: string | null; // "none" when the repo has no recognized license, null when unknown
  vendored_path: string | null;
  signals: CatalogRow["signals"] | null;
  status: string | null; // why a link-only skill isn't vendored
}
