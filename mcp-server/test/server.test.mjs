import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { after, before, test } from "node:test";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { createServer } from "../dist/server.js";
import { loadSkills, pickFolder, safeJoin } from "../dist/data.js";
import { parseGitHub } from "../dist/normalize.js";
import { CATEGORIES } from "../dist/types.js";

const root = fileURLToPath(new URL("../../", import.meta.url));
process.env.DEV_SKILLS_DIR = root; // test against this checkout, not GitHub
const rows = (f) => JSON.parse(readFileSync(root + f, "utf8"));
const catalog = rows("catalog.json");
const external = rows("external.json");

const client = new Client({ name: "test", version: "0" });
const raw = (name, args = {}) => client.callTool({ name, arguments: args });
const call = async (name, args) => {
  const res = await raw(name, args);
  assert.ok(!res.isError, res.content[0].text);
  return JSON.parse(res.content[0].text);
};

before(async () => {
  const [a, b] = InMemoryTransport.createLinkedPair();
  await Promise.all([createServer().connect(a), client.connect(b)]);
});
after(() => client.close());

test("category labels match scripts/classify.py", () => {
  const block = readFileSync(root + "scripts/classify.py", "utf8").match(/TAXONOMY = \[([\s\S]*?)\n\]/)[1];
  const py = Object.fromEntries([...block.matchAll(/^ \("([^"]+)", "([^"]+)"/gm)].map((m) => [m[1], m[2]]));
  const { "non-dev": _, ...labels } = CATEGORIES;
  assert.deepEqual(labels, py);
});

test("every skill has a unique id and a known category", async () => {
  const all = await loadSkills(true);
  assert.equal(new Set(all.map((s) => s.id.toLowerCase())).size, all.length);
  assert.ok(all.every((s) => s.category in CATEGORIES));
  for (const s of all) if (s.vendored_path) assert.equal(s.vendored_path, `vendor/${s.id}`);
});

test("GitHub links parse into a readable location", () => {
  const at = (link) => { const g = parseGitHub(link); return g && [g.repo, g.ref, g.folder, g.doc]; };
  assert.deepEqual(at("https://github.com/a/b/tree/main/skills/x"), ["a/b", "main", "skills/x", "SKILL.md"]);
  assert.deepEqual(at("https://github.com/a/b/blob/main/agents/x.md"), ["a/b", "main", "agents", "x.md"]);
  assert.deepEqual(at("https://github.com/a/b"), ["a/b", "HEAD", null, "SKILL.md"]);
  assert.equal(at("https://example.com/a/b"), null);
  assert.equal(at(null), null);
});

test("a repo-only link resolves to the folder named after the skill", () => {
  const paths = ["README.md", "x/deep/skills/tdd/SKILL.md", "skills/tdd/SKILL.md", "skills/other/SKILL.md"];
  assert.equal(pickFolder(paths, "owner/TDD"), "skills/tdd");
  assert.equal(pickFolder(paths, "missing"), null);
  assert.equal(pickFolder(["SKILL.md", "README.md"], "anything"), "");
});

test("list_categories counts every curated skill", async () => {
  const r = await call("list_categories");
  assert.equal(r.total_skills, catalog.length + external.length);
  assert.equal(r.categories.reduce((n, c) => n + c.skills, 0), r.total_skills);
});

test("search ranks relevant skills first and pages", async () => {
  const r = await call("search_skills", { query: "pull request code review", limit: 5 });
  assert.equal(r.count, 5);
  assert.ok(r.skills.filter((s) => s.category === "code-review-prs").length >= 4);
  const next = await call("search_skills", { query: "pull request code review", limit: 5, offset: 5 });
  assert.ok(!next.skills.some((s) => r.skills.some((p) => p.id === s.id)));
});

test("filters and sort compose", async () => {
  const r = await call("search_skills", { category: ["debugging", "mobile"], license: "mit", min_quality: 3, vendored: true, sort: "stars", limit: 100 });
  const want = catalog.filter((s) => ["debugging", "mobile"].includes(s.category) && s.license === "MIT" && s.quality >= 3);
  assert.equal(r.total, want.length);
  assert.ok(r.skills.every((s, i, a) => i === 0 || a[i - 1].stars >= s.stars));
});

test("the long tail is opt-in", async () => {
  const curated = await call("search_skills", { query: "kubernetes" });
  const all = await call("search_skills", { query: "kubernetes", include_long_tail: true });
  assert.ok(all.total > curated.total * 3);
  assert.ok(curated.skills.every((s) => s.tier !== "long-tail"));
});

test("get_skill returns SKILL.md, files and paging", async () => {
  const s = catalog[0];
  const id = s.vendored_path.slice("vendor/".length);
  const r = await call("get_skill", { skill: id, max_chars: 500 });
  const text = readFileSync(`${root}${s.vendored_path}/SKILL.md`, "utf8");
  assert.equal(r.skill_md.content, text.slice(0, 500));
  assert.equal(r.skill_md.next_offset, 500);
  assert.ok(r.files.some((f) => f.path === "SKILL.md"));
});

test("ambiguous and unknown names explain what to do", async () => {
  const counts = new Map();
  for (const s of [...catalog, ...external]) counts.set(s.name, (counts.get(s.name) ?? 0) + 1);
  const dup = [...counts].find(([, n]) => n > 1)[0];
  const many = await raw("get_skill", { skill: dup });
  assert.ok(many.isError && /Call again with one of these ids/.test(many.content[0].text));
  const none = await raw("get_skill", { skill: "no-such-skill-xyz" });
  assert.ok(none.isError && /search_skills/.test(none.content[0].text));
});

test("read_skill_file stays inside the skill folder", async () => {
  const id = catalog[0].vendored_path.slice("vendor/".length);
  assert.match((await call("read_skill_file", { skill: id, file: "LICENSE.txt" })).content, /Apache License/);
  for (const file of ["../../../../README.md", "/etc/passwd", "a/../../x", "..\\x"]) {
    const r = await raw("read_skill_file", { skill: id, file });
    assert.ok(r.isError && /Invalid file path/.test(r.content[0].text), file);
  }
  assert.throws(() => safeJoin("", "../x"));
  assert.equal(safeJoin("", "SKILL.md"), "SKILL.md");
});

test("analyze_skills totals add up", async () => {
  const r = await call("analyze_skills", { group_by: "license", limit: 100 });
  assert.equal(r.groups.reduce((n, g) => n + g.skills, 0), catalog.length + external.length);
  const mit = r.groups.find((g) => g.group === "MIT");
  assert.equal(mit.vendored, catalog.filter((s) => s.license === "MIT").length);
  assert.equal(mit.top.length, 3);
});
