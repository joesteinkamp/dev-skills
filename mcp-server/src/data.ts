import { readFile, readdir, realpath, stat } from "node:fs/promises";
import path from "node:path";
import { normalizeCatalog, normalizeExternal, normalizeIndex, uniqueIds } from "./normalize.js";
import type { CatalogRow, ExternalRow, GitHubLocation, IndexRow, Skill } from "./types.js";

export interface SkillFile {
  path: string;
  bytes?: number;
}

export interface ByteBudget {
  used: number;
  limit: number;
}

const REPO = "joesteinkamp/dev-skills";
const BRANCH = "main";
const CACHE_TTL_MS = 60 * 60 * 1000; // 1 hour
const TIMEOUT_MS = 60_000;

// Set DEV_SKILLS_DIR to a local clone to read from disk instead of GitHub.
const localDir = () => process.env.DEV_SKILLS_DIR || null;

const encodePath = (p: string) => p.split("/").map(encodeURIComponent).join("/");
const rawUrl = (repo: string, ref: string, file: string) =>
  `https://raw.githubusercontent.com/${repo}/${encodePath(ref)}/${encodePath(file)}`;

async function get(url: string): Promise<Response> {
  const headers: Record<string, string> = { "User-Agent": "dev-skills-mcp" };
  if (url.startsWith("https://api.github.com/")) {
    headers.Accept = "application/vnd.github+json";
    const token = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  const res = await fetch(url, {
    headers,
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText} from ${url}`);
  return res;
}

/** Join a caller-supplied relative path onto a folder, refusing anything that escapes it. */
export function safeJoin(base: string, rel: string): string {
  const joined = path.posix.normalize(path.posix.join(base, rel));
  if (rel.includes("\\") || rel.includes("\0") || path.posix.isAbsolute(rel) || (base && !joined.startsWith(`${base}/`)) || joined.startsWith("..")) {
    throw new Error(`Invalid file path: ${rel}`);
  }
  return joined;
}

/** Read a file of this repository, from the local clone or from GitHub, optionally enforcing a shared byte budget. */
export async function readRepoFile(file: string, budget?: ByteBudget): Promise<Buffer> {
  const dir = localDir();
  if (!dir) {
    const res = await get(rawUrl(REPO, BRANCH, file));
    if (!budget) return Buffer.from(await res.arrayBuffer());
    const clHeader = res.headers.get("content-length");
    if (clHeader !== null) {
      const cl = Number(clHeader);
      if (Number.isFinite(cl) && cl >= 0 && budget.used + cl > budget.limit) {
        await res.body?.cancel().catch(() => {});
        throw new Error(`Exceeded byte limit of ${budget.limit} bytes while downloading ${file}`);
      }
    }
    if (!res.body) return Buffer.alloc(0);
    const reader = res.body.getReader();
    const chunks: Uint8Array[] = [];
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      budget.used += value.byteLength;
      if (budget.used > budget.limit) {
        await reader.cancel().catch(() => {});
        throw new Error(`Exceeded byte limit of ${budget.limit} bytes while downloading ${file}`);
      }
      chunks.push(value);
    }
    return Buffer.concat(chunks);
  }
  const root = await realpath(dir);
  const target = await realpath(path.join(root, file)); // resolves symlinks before the containment check
  if (!target.startsWith(root + path.sep)) throw new Error(`Invalid file path: ${file}`);
  if (budget) {
    const size = (await stat(target)).size;
    if (budget.used + size > budget.limit) {
      throw new Error(`Exceeded byte limit of ${budget.limit} bytes while reading ${file}`);
    }
    budget.used += size;
    const buf = await readFile(target);
    if (buf.length > size) {
      budget.used += buf.length - size;
      if (budget.used > budget.limit) {
        throw new Error(`Exceeded byte limit of ${budget.limit} bytes while reading ${file}`);
      }
    } else if (buf.length < size) {
      budget.used -= size - buf.length;
    }
    return buf;
  }
  return readFile(target);
}

const cache = new Map<string, { at: number; value: Promise<unknown> }>();

function cached<T>(key: string, load: () => Promise<T>): Promise<T> {
  const hit = cache.get(key) as { at: number; value: Promise<T> } | undefined;
  if (hit && Date.now() - hit.at < CACHE_TTL_MS) return hit.value;
  // If a refresh fails, keep serving the previous copy; without one, let the next call retry.
  const value = load().catch((err) => {
    if (hit) return hit.value;
    cache.delete(key);
    throw err;
  });
  cache.set(key, { at: Date.now(), value });
  return value;
}

const rows = async <T>(file: string) => JSON.parse((await readRepoFile(file)).toString("utf8")) as T[];

const loadCurated = () =>
  cached("curated", async () => {
    const [catalog, external] = await Promise.all([rows<CatalogRow>("catalog.json"), rows<ExternalRow>("external.json")]);
    return uniqueIds([...normalizeCatalog(catalog), ...normalizeExternal(external)]);
  });

export async function loadSkills(includeLongTail = false): Promise<Skill[]> {
  if (!includeLongTail) return loadCurated();
  const [curated, index] = await Promise.all([
    loadCurated(),
    cached("long-tail", async () => normalizeIndex(await rows<IndexRow>("index-all.json"))),
  ]);
  // The index lists every skill found, including the curated ones.
  const seen = new Set(curated.map((s) => s.id.toLowerCase()));
  return [...curated, ...index.filter((s) => !seen.has(s.id.toLowerCase()))];
}

type Tree = { path: string; type: string; size?: number }[];

async function githubTree(repo: string, ref: string): Promise<Tree> {
  const res = await get(`https://api.github.com/repos/${repo}/git/trees/${encodeURIComponent(ref)}?recursive=1`);
  return ((await res.json()) as { tree: Tree }).tree;
}

async function fetchSkillFiles(folder: string, dir: string | null): Promise<SkillFile[]> {
  if (dir) {
    const repoRoot = await realpath(dir);
    const root = await realpath(path.join(repoRoot, folder)); // resolves symlinks before the containment check
    if (!root.startsWith(repoRoot + path.sep)) throw new Error(`Invalid skill path: ${folder}`);
    const entries = await readdir(root, { recursive: true, withFileTypes: true });
    const files = await Promise.all(
      entries
        .filter((e) => e.isFile())
        .map(async (e) => {
          const full = path.join(e.parentPath ?? e.path, e.name);
          const s = await stat(full);
          return {
            path: path.relative(root, full).split(path.sep).join("/"),
            bytes: s.size,
          };
        })
    );
    return files.sort((a, b) => a.path.localeCompare(b.path));
  }
  const tree = await githubTree(REPO, `${BRANCH}:${folder}`);
  return tree.filter((t) => t.type === "blob").map((t) => ({ path: t.path, bytes: t.size }));
}

/** List the files in a vendored skill's folder. */
export function listFiles(skill: Skill): Promise<SkillFile[]> {
  const folder = skill.vendored_path!;
  const dir = localDir();
  return cached(`files:${dir ?? "github"}:${folder}`, () => fetchSkillFiles(folder, dir));
}

/** Pick a skill's folder out of a repo's file paths: the shallowest one named after it, or the repo's only skill. */
export function pickFolder(paths: string[], name: string): string | null {
  const folders = paths.filter((p) => path.posix.basename(p) === "SKILL.md").map((p) => p.slice(0, -"/SKILL.md".length));
  const want = name.split("/").pop()!.toLowerCase();
  const named = folders.filter((f) => path.posix.basename(f).toLowerCase() === want);
  named.sort((a, b) => a.split("/").length - b.split("/").length || a.localeCompare(b));
  return named[0] ?? (folders.length === 1 ? folders[0] : null);
}

/** Many link-only entries name only a repo, so look for the skill's folder in it. */
function findFolder(skill: Skill, gh: GitHubLocation): Promise<string> {
  return cached(`folder:${skill.id}`, async () => {
    const tree = await githubTree(gh.repo, gh.ref);
    const folder = pickFolder(tree.filter((t) => t.type === "blob").map((t) => t.path), skill.name);
    if (folder === null) throw new Error(`Couldn't tell which folder of ${gh.repo} holds this skill. Open it at https://github.com/${gh.repo}`);
    return folder;
  });
}

/** Read a file from a skill (its main document by default): this repo's copy when vendored, otherwise the upstream GitHub repo. */
export async function readSkillFile(skill: Skill, rel = skill.github?.doc ?? "SKILL.md"): Promise<{ text: string; url: string }> {
  let bytes: Buffer;
  let url: string;
  if (skill.vendored_path) {
    const file = safeJoin(skill.vendored_path, rel);
    url = `https://github.com/${REPO}/blob/${BRANCH}/${encodePath(file)}`;
    bytes = await readRepoFile(file);
  } else if (skill.github) {
    const gh = skill.github;
    safeJoin("", rel); // reject bad paths before any network call
    url = rawUrl(gh.repo, gh.ref, safeJoin(gh.folder ?? (await findFolder(skill, gh)), rel));
    bytes = Buffer.from(await (await get(url)).arrayBuffer());
  } else {
    throw new Error(`The catalog has no GitHub location for this skill. Open it at ${skill.source_url}`);
  }
  if (bytes.subarray(0, 8000).includes(0)) throw new Error(`${rel} is a binary file. Open it at ${url}`);
  return { text: bytes.toString("utf8"), url };
}
