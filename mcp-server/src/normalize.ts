import path from "node:path";
import type { CatalogRow, ExternalRow, GitHubLocation, IndexRow, Skill } from "./types.js";

/** Read the repo, ref and folder out of a github.com repo, /tree/ or /blob/ link. */
export function parseGitHub(link: string | null): GitHubLocation | null {
  if (!link) return null;
  const url = new URL(link);
  if (url.hostname !== "github.com") return null;
  const [owner, name, kind, ref, ...rest] = url.pathname.split("/").filter(Boolean).map(decodeURIComponent);
  if (!owner || !name) return null;
  const repo = `${owner}/${name.replace(/\.git$/, "")}`;
  const file = rest.join("/");
  if (kind === "tree" && ref) return { repo, ref, folder: file, doc: "SKILL.md" };
  if (kind === "blob" && ref && file) {
    const folder = path.posix.dirname(file);
    return { repo, ref, folder: folder === "." ? "" : folder, doc: path.posix.basename(file) };
  }
  return { repo, ref: "HEAD", folder: null, doc: "SKILL.md" };
}

/** owner/repo/folder, plus the file name when it isn't a SKILL.md. */
const locationId = (gh: GitHubLocation) => [gh.repo, gh.folder, gh.doc === "SKILL.md" ? "" : gh.doc].filter(Boolean).join("/");

const starScore = (stars: number | null) => Math.round(Math.log10((stars ?? 0) + 1) * 100) / 100;

/** Several entries can share a link, so number the repeats. */
export function uniqueIds(skills: Skill[]): Skill[] {
  const seen = new Map<string, number>();
  for (const s of skills) {
    const key = s.id.toLowerCase();
    const n = (seen.get(key) ?? 0) + 1;
    seen.set(key, n);
    if (n > 1) s.id += `~${n}`;
  }
  return skills;
}

export const normalizeCatalog = (rows: CatalogRow[]): Skill[] =>
  rows.map((r) => {
    const folder = path.posix.dirname(r.path);
    const github = { repo: r.repo, ref: r.commit, folder: folder === "." ? "" : folder, doc: "SKILL.md" };
    return {
      id: locationId(github),
      name: r.name,
      description: r.description,
      category: r.category,
      tags: r.tags,
      tier: "vendored",
      source_url: r.source_url,
      listed_on: "github.com",
      github,
      quality: r.quality,
      score: r.score,
      stars: r.stars,
      license: r.license ?? "none",
      vendored_path: r.vendored_path,
      signals: r.signals,
      status: null,
    };
  });

export const normalizeExternal = (rows: ExternalRow[]): Skill[] =>
  rows.map((r) => {
    const github = parseGitHub(r.github_url);
    return {
      id: !github ? `${r.source}#${r.name}` : github.folder === null ? `${github.repo}#${r.name}` : locationId(github),
      name: r.name,
      description: r.description ?? "",
      category: r.category,
      tags: r.tags,
      tier: "link-only",
      source_url: r.url,
      listed_on: r.source,
      github,
      quality: null,
      score: starScore(r.stars),
      stars: r.stars,
      license: null,
      vendored_path: null,
      signals: null,
      status: r.status,
    };
  });

export const normalizeIndex = (rows: IndexRow[]): Skill[] =>
  uniqueIds(
    rows.map((r) => {
      const github = parseGitHub(r.url);
      return {
        id: github ? locationId(github) : r.url,
        name: r.name,
        description: r.description,
        category: r.category_guess,
        tags: [],
        tier: "long-tail",
        source_url: r.url,
        listed_on: "github.com",
        github,
        quality: null,
        score: starScore(r.stars),
        stars: r.stars,
        license: r.license ?? "none",
        vendored_path: null,
        signals: null,
        status: null,
      };
    })
  );
