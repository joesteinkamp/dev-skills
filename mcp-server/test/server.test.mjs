import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync, realpathSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { after, before, test } from "node:test";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { createServer } from "../dist/server.js";
import { listFiles, loadSkills, pickFolder, readRepoFile, safeJoin } from "../dist/data.js";
import { parseGitHub } from "../dist/normalize.js";
import { classifyFiles } from "../dist/stage.js";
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

test("server instructions describe confirmation and staging workflow", () => {
  const instructions = client.getInstructions();
  assert.ok(instructions, "expected server instructions");
  assert.match(instructions, /suggest_skills/);
  assert.match(instructions, /stage_skill/);
  assert.match(instructions, /cleanup_staged_skills/);
  assert.match(instructions, /confirm/i);
});

test("classifyFiles separates scripts, binaries, references, and bookkeeping", () => {
  const c = classifyFiles([
    { path: "SKILL.md", bytes: 100 },
    { path: "SOURCE.md", bytes: 50 },
    { path: "LICENSE.upstream", bytes: 20 },
    { path: "scripts/run.py", bytes: 30 },
    { path: "scripts/deploy.sh", bytes: 30 },
    { path: "scripts/check.mjs", bytes: 30 },
    { path: "scripts/helper.js", bytes: 30 },
    { path: "scripts/merge.ts", bytes: 30 },
    { path: "scripts/impeccable", bytes: 30 },
    { path: "bin/om", bytes: 30 },
    { path: "scripts/VERSION", bytes: 5 },
    { path: "scripts/LICENSE", bytes: 10 },
    { path: "scripts/.gitignore", bytes: 5 },
    { path: "examples/Comp.tsx", bytes: 40 },
    { path: "references/guide.md", bytes: 80 },
    { path: "assets/preview.png", bytes: 200 },
    { path: "assets/font.woff2", bytes: 300 },
    { path: "templates/deck.pptx", bytes: 400 },
  ]);
  assert.equal(c.total_files, 18);
  assert.equal(
    c.total_bytes,
    100 + 50 + 20 + 30 * 7 + 5 + 10 + 5 + 40 + 80 + 200 + 300 + 400
  );
  assert.deepEqual(c.scripts, [
    "scripts/run.py",
    "scripts/deploy.sh",
    "scripts/check.mjs",
    "scripts/helper.js",
    "scripts/merge.ts",
    "scripts/impeccable",
    "bin/om",
  ]);
  assert.deepEqual(c.binaries, ["assets/preview.png", "assets/font.woff2", "templates/deck.pptx"]);
  assert.deepEqual(c.references, ["references/guide.md"]);
  assert.deepEqual(c.other, ["scripts/VERSION", "scripts/LICENSE", "scripts/.gitignore", "examples/Comp.tsx"]);
});

test("suggest_skills returns vendored candidates with file classification and filters", async () => {
  const curated = await loadSkills(false);
  const vendored = curated.filter((s) => s.tier === "vendored");

  const r = await call("suggest_skills", {
    task: "pull request code review",
    category: ["code-review-prs"],
    min_quality: 3,
    limit: 3,
  });
  assert.equal(r.confirmation_required, true);
  assert.match(r.workflow, /confirm/i);
  assert.ok(r.suggestions.length >= 1 && r.suggestions.length <= 3);
  for (const s of r.suggestions) {
    assert.equal(s.tier, "vendored");
    assert.equal(s.category, "code-review-prs");
    assert.equal(s.category_label, CATEGORIES["code-review-prs"]);
    assert.ok(s.quality >= 3);
    assert.ok(["read_only", "stage_temporarily", "inspect_first"].includes(s.recommended_load));
    assert.ok(s.files_summary);
    assert.equal(typeof s.files_summary.total_files, "number");
    assert.equal(typeof s.files_summary.total_bytes, "number");
    assert.equal(typeof s.files_summary.has_scripts, "boolean");
    assert.ok(Array.isArray(s.files_summary.scripts));
    assert.equal(typeof s.files_summary.has_binaries, "boolean");
  }

  // allow_scripts=false filters out skills shipping scripts
  const noScripts = await call("suggest_skills", {
    task: "testing",
    allow_scripts: false,
    limit: 5,
  });
  assert.ok(noScripts.suggestions.length > 0);
  if (noScripts.suggestions.length === 5) {
    assert.doesNotMatch(noScripts.note ?? "", /Inspected the top/);
  }
  for (const s of noScripts.suggestions) {
    assert.equal(s.files_summary.has_scripts, false);
    assert.equal(s.files_summary.scripts.length, 0);
    assert.notEqual(s.recommended_load, "inspect_first");
  }

  const nameCounts = new Map();
  for (const s of vendored) {
    const k = s.name.toLowerCase();
    nameCounts.set(k, (nameCounts.get(k) ?? 0) + 1);
  }
  const classifyLocal = (s) => {
    const dir = root + s.vendored_path;
    const files = readdirSync(dir, { recursive: true, withFileTypes: true })
      .filter((e) => e.isFile())
      .map((e) => ({ path: path.relative(dir, path.join(e.parentPath ?? e.path, e.name)).split(path.sep).join("/") }));
    return classifyFiles(files);
  };

  // Verify both stage_temporarily and read_only recommendations occur in real catalog data
  const scriptSkill = vendored.find(
    (s) => nameCounts.get(s.name.toLowerCase()) === 1 && classifyLocal(s).scripts.length > 0
  );
  assert.ok(scriptSkill);
  const withScripts = await call("suggest_skills", {
    task: scriptSkill.name,
    category: [scriptSkill.category],
    limit: 5,
  });
  const scriptHit = withScripts.suggestions.find((s) => s.id === scriptSkill.id);
  assert.ok(scriptHit, "expected script-bearing skill in suggestions");
  assert.equal(scriptHit.recommended_load, "stage_temporarily");

  const readOnlySkill = vendored.find((s) => {
    if (nameCounts.get(s.name.toLowerCase()) !== 1) return false;
    const cls = classifyLocal(s);
    return cls.scripts.length === 0 && cls.binaries.length === 0;
  });
  assert.ok(readOnlySkill);
  const readOnlyRes = await call("suggest_skills", {
    task: readOnlySkill.name,
    category: [readOnlySkill.category],
    allow_scripts: false,
    limit: 5,
  });
  const readOnlyHit = readOnlyRes.suggestions.find((s) => s.id === readOnlySkill.id);
  assert.ok(readOnlyHit, "expected read-only skill in suggestions");
  assert.equal(readOnlyHit.recommended_load, "read_only");

  // Category fallback when task words do not match
  const fallback = await call("suggest_skills", {
    task: "zzzxqvbnm12345nonexistent",
    category: ["git-version-control"],
    limit: 2,
  });
  assert.ok(fallback.suggestions.length > 0);
  assert.match(fallback.note ?? "", /No direct text matches/i);

  // Empty result with hint
  const empty = await call("suggest_skills", { task: "zzzxqvbnm12345nonexistent" });
  assert.equal(empty.total_matches, 0);
  assert.equal(empty.suggestions.length, 0);
  assert.ok(empty.hint);
});

test("stage_skill enforces confirmation and vendored-only checks, copies assets, and handles re-staging", async () => {
  const curated = await loadSkills(false);
  const vendored = curated.filter((s) => s.tier === "vendored");
  const linkOnly = curated.filter((s) => s.tier === "link-only");

  const unconfirmed = await raw("stage_skill", { skill: vendored[0].id, user_confirmed: false });
  assert.ok(unconfirmed.isError);
  assert.match(unconfirmed.content[0].text, /confirmation/i);

  const linkOnlyRes = await raw("stage_skill", { skill: linkOnly[0].id, user_confirmed: true });
  assert.ok(linkOnlyRes.isError);
  assert.match(linkOnlyRes.content[0].text, /link-only|vendored/i);

  // Find a small vendored skill containing both a script and a reference file
  const candidates = vendored
    .map((s) => {
      const dir = root + s.vendored_path;
      const files = readdirSync(dir, { recursive: true, withFileTypes: true })
        .filter((e) => e.isFile())
        .map((e) => {
          const full = path.join(e.parentPath ?? e.path, e.name);
          return { path: path.relative(dir, full).split(path.sep).join("/"), bytes: readFileSync(full).length };
        });
      const cls = classifyFiles(files);
      return { skill: s, cls };
    })
    .filter((x) => x.cls.scripts.length > 0 && x.cls.references.length > 0)
    .sort((a, b) => a.cls.total_bytes - b.cls.total_bytes);

  assert.ok(candidates.length > 0, "expected a vendored skill with both scripts and references");
  const { skill, cls } = candidates[0];

  const first = await call("stage_skill", { skill: skill.id, user_confirmed: true });
  assert.equal(first.already_staged, false);
  assert.equal(first.commit, skill.github.ref);
  assert.equal(first.license, skill.license);
  assert.ok(existsSync(first.staged_dir));
  const tmpRoot = realpathSync(os.tmpdir());
  assert.ok(first.staged_dir.startsWith(tmpRoot + path.sep));
  assert.ok(first.skill_md_path && existsSync(first.skill_md_path));
  assert.deepEqual(readFileSync(first.skill_md_path), readFileSync(`${root}${skill.vendored_path}/SKILL.md`));

  const scriptRel = cls.scripts[0];
  const refRel = cls.references[0];
  assert.ok(Array.isArray(first.files));
  assert.ok(first.files.includes("SKILL.md"));
  assert.ok(first.files.includes(scriptRel));
  assert.ok(first.files.includes(refRel));
  assert.deepEqual(
    readFileSync(path.join(first.staged_dir, scriptRel)),
    readFileSync(`${root}${skill.vendored_path}/${scriptRel}`)
  );
  assert.deepEqual(
    readFileSync(path.join(first.staged_dir, refRel)),
    readFileSync(`${root}${skill.vendored_path}/${refRel}`)
  );

  const second = await call("stage_skill", { skill: skill.id, user_confirmed: true });
  assert.equal(second.already_staged, true);
  assert.equal(second.staged_dir, first.staged_dir);

  // Externally removed directory is cleanly re-staged
  rmSync(first.staged_dir, { recursive: true, force: true });
  assert.ok(!existsSync(first.staged_dir));
  const third = await call("stage_skill", { skill: skill.id, user_confirmed: true });
  assert.equal(third.already_staged, false);
  assert.ok(existsSync(third.staged_dir));

  const cleaned = await call("cleanup_staged_skills");
  assert.deepEqual(cleaned.removed, [skill.id]);
  assert.deepEqual(cleaned.remaining, []);
  assert.ok(!existsSync(first.staged_dir));
  assert.ok(!existsSync(path.dirname(first.staged_dir)));
});

test("stage_skill and cleanup_staged_skills handle duplicate names and partial/idempotent cleanup", async () => {
  const vendored = (await loadSkills(false)).filter((s) => s.tier === "vendored");
  const byName = new Map();
  for (const s of vendored) {
    const k = s.name.toLowerCase();
    const list = byName.get(k) ?? [];
    list.push(s);
    byName.set(k, list);
  }
  const dupGroup = [...byName.values()].find((list) => list.length >= 2);
  assert.ok(dupGroup, "expected duplicate skill names in catalog.json");
  const [a, b] = dupGroup;

  const stagedA = await call("stage_skill", { skill: a.id, user_confirmed: true });
  const stagedB = await call("stage_skill", { skill: b.id, user_confirmed: true });
  assert.notEqual(stagedA.staged_dir, stagedB.staged_dir);
  assert.ok(existsSync(stagedA.staged_dir));
  assert.ok(existsSync(stagedB.staged_dir));
  const sessionRoot = path.dirname(stagedA.staged_dir);
  assert.equal(path.dirname(stagedB.staged_dir), sessionRoot);

  const ambiguous = await raw("cleanup_staged_skills", { skill: a.name });
  assert.ok(ambiguous.isError);
  assert.ok(ambiguous.content[0].text.includes(a.id));
  assert.ok(ambiguous.content[0].text.includes(b.id));

  const partial = await call("cleanup_staged_skills", { skill: a.id });
  assert.deepEqual(partial.removed, [a.id]);
  assert.deepEqual(partial.remaining, [b.id]);
  assert.ok(!existsSync(stagedA.staged_dir));
  assert.ok(existsSync(stagedB.staged_dir));

  const rest = await call("cleanup_staged_skills");
  assert.deepEqual(rest.removed, [b.id]);
  assert.deepEqual(rest.remaining, []);
  assert.ok(!existsSync(stagedB.staged_dir));
  assert.ok(!existsSync(sessionRoot));

  const noop = await call("cleanup_staged_skills");
  assert.deepEqual(noop.removed, []);
  assert.equal(noop.removed_count, 0);
  assert.deepEqual(noop.remaining, []);
});

test("staged skills are cleaned up automatically when the server closes", async () => {
  const vendored = (await loadSkills(false)).filter((s) => s.tier === "vendored");
  const isoClient = new Client({ name: "iso-test", version: "0" });
  const [a, b] = InMemoryTransport.createLinkedPair();
  await Promise.all([createServer().connect(a), isoClient.connect(b)]);

  const res = await isoClient.callTool({
    name: "stage_skill",
    arguments: { skill: vendored[0].id, user_confirmed: true },
  });
  assert.ok(!res.isError, res.content[0].text);
  const staged = JSON.parse(res.content[0].text);
  const sessionRoot = path.dirname(staged.staged_dir);
  assert.ok(existsSync(staged.staged_dir));
  assert.ok(existsSync(sessionRoot));

  await isoClient.close();
  assert.ok(!existsSync(staged.staged_dir));
  assert.ok(!existsSync(sessionRoot));
});

test("concurrent stage_skill calls share one session root and clean up completely", async () => {
  const vendored = (await loadSkills(false)).filter((s) => s.tier === "vendored");
  const [resA, resB] = await Promise.all([
    call("stage_skill", { skill: vendored[0].id, user_confirmed: true }),
    call("stage_skill", { skill: vendored[1].id, user_confirmed: true }),
  ]);
  const rootA = path.dirname(resA.staged_dir);
  const rootB = path.dirname(resB.staged_dir);
  assert.equal(rootA, rootB);
  assert.ok(existsSync(resA.staged_dir));
  assert.ok(existsSync(resB.staged_dir));

  const cleaned = await call("cleanup_staged_skills");
  assert.equal(cleaned.removed_count, 2);
  assert.deepEqual(cleaned.remaining, []);
  assert.ok(!existsSync(rootA));
});

test("listFiles rejects paths escaping DEV_SKILLS_DIR, reports bytes, and readRepoFile enforces ByteBudget", async () => {
  const vendored = (await loadSkills(false)).filter((s) => s.tier === "vendored");
  await assert.rejects(
    () => listFiles({ ...vendored[0], vendored_path: "../../.." }),
    /Invalid skill path/
  );
  const files = await listFiles(vendored[0]);
  assert.ok(files.length > 0);
  for (const f of files) {
    assert.equal(typeof f.bytes, "number");
    assert.ok(f.bytes >= 0);
  }
  const budget = { used: 0, limit: 10 };
  await assert.rejects(
    () => readRepoFile(`${vendored[0].vendored_path}/SKILL.md`, budget),
    /Exceeded byte limit/
  );
});
