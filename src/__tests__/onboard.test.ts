// repo_onboard: pure helpers (stack, CI text, registry line) and the safety rules read from the tool source.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { checksFor, ciTemplate, contextSkeleton, detectStack, registryAdd } from "../onboard-lib.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const toolSrc = readFileSync(join(root, "cloudflare", "onboard-tool.ts"), "utf8");
const workerSrc = readFileSync(join(root, "cloudflare", "worker.ts"), "utf8");
const registry = readFileSync(join(root, "registry", "repos.json"), "utf8");

test("stack is read from top-level files", () => {
  assert.equal(detectStack(["README.md", "requirements.txt"]), "python");
  assert.equal(detectStack(["pyproject.toml"]), "python");
  assert.equal(detectStack(["package.json", "src/a.ts"]), "node");
  assert.equal(detectStack(["README.md", "app/requirements.txt"]), undefined);
});

test("CI text uses the job names that ship's ci_check expects and the real default branch", () => {
  const py = ciTemplate("python", "main");
  assert.ok(py.includes("name: Python tests") && py.includes('branches: ["main"]') && py.includes("branches: [dev]"));
  assert.ok(py.includes("[ $? -eq 5 ]"), "no tests yet must not turn CI red");
  assert.ok(py.includes("${{ github.ref_name }}"), "the run-name expression must stay literal");
  const node = ciTemplate("node", "master");
  assert.ok(node.includes("name: Typecheck and test") && node.includes('branches: ["master"]'));
  assert.ok(py.endsWith("\n") && node.endsWith("\n"));
});

test("registry line is added without touching the other lines", () => {
  const entry = { types: ["core", "app"], role: "Test bot, Python", checks: checksFor("python") };
  const next = registryAdd(registry, "zz-onboard-test", entry);
  assert.ok(next, "the live registry layout must accept a new line");
  const parsed = JSON.parse(next) as { repos: Record<string, { types: string[]; role: string }> };
  assert.deepEqual(parsed.repos["zz-onboard-test"].types, ["core", "app"]);
  const before = JSON.parse(registry) as { repos: Record<string, unknown> };
  for (const k of Object.keys(before.repos)) assert.deepEqual(parsed.repos[k], before.repos[k]);
  for (const line of registry.split("\n")) assert.ok(next.includes(line), `line changed: ${line.slice(0, 60)}`);
  assert.equal(registryAdd(next, "zz-onboard-test", entry), undefined, "a second call must be a no-op");
});

test("registry add fails loudly when the layout changed", () => {
  assert.throws(() => registryAdd('{"repos":{}}', "x", { types: ["core"], role: "r", checks: "c" }), /layout changed/);
});

test("context note is short and honest", () => {
  const c = contextSkeleton("demo", "app", "Demo bot", checksFor(undefined));
  assert.ok(c.startsWith("# demo") && c.includes("not verified") && c.length < 600);
});

test("tool source: default branch is touched only with exec_on_main, never silently", () => {
  assert.ok(workerSrc.includes("registerOnboardTool(server, controlEnv"), "worker.ts must register repo_onboard");
  assert.ok(toolSrc.includes('server.registerTool("repo_onboard"'));
  const commits = [...toolSrc.matchAll(/commitMany\(([^,]+),\s*([^,]+),/g)].map((m) => `${m[1].trim()}:${m[2].trim()}`);
  assert.deepEqual(commits, ["commitMany(t:WORK_BRANCH".replace("commitMany(", ""), "t:WORK_BRANCH", "t:def", "env:WORK_BRANCH"], `unexpected commit targets: ${commits.join(" | ")}`);
  assert.ok(/else if \(exec_on_main\) \{\s*const sha = await commitMany\(t, def,/.test(toolSrc), "the default-branch commit must sit behind exec_on_main");
  assert.ok(toolSrc.includes("/GitHub 404/"), "only a missing dev branch may be created; other errors must stop");
});
