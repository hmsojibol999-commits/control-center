import assert from "node:assert/strict";
import test from "node:test";
import { createState, findState, isStateOnly, type Io, type Place } from "../project-store.js";

const key = (p: Place) => `${p.repo ?? "engine"}@${p.branch}:${p.path}`;
function fake(failRepo?: string) {
  const files = new Map<string, unknown>();
  const io: Io = {
    async read<T>(p: Place) { return files.has(key(p)) ? { data: files.get(key(p)) as T, sha: "s" } : null; },
    async write(p, data) { if (p.repo && p.repo === failRepo) throw new Error("GitHub 404"); files.set(key(p), data); },
  };
  return { files, io };
}

test("other repo: state goes to its dev, engine keeps only a pointer", async () => {
  const { files, io } = fake();
  assert.equal(await createState(io, "a", { name: "A" }, "app", "engine"), undefined);
  assert.deepEqual(files.get("engine@claude-state:projects/a.json"), { slug: "a", stateRepo: "app" });
  assert.deepEqual((await findState(io, "a"))?.data, { name: "A" });
});

test("engine project and old full state are read from claude-state", async () => {
  const { files, io } = fake();
  await createState(io, "e", { name: "E" }, "Engine", "engine");
  files.set("engine@claude-state:projects/old.json", { name: "Old", repo: "app" });
  assert.equal((await findState(io, "e"))?.place.repo, undefined);
  assert.deepEqual((await findState(io, "old"))?.data, { name: "Old", repo: "app" });
});

test("repo that cannot be written: state stays in the engine with a warning", async () => {
  const { io } = fake("new-repo");
  assert.match((await createState(io, "n", { name: "N" }, "new-repo", "engine")) ?? "", /saved in engine/);
  assert.deepEqual((await findState(io, "n"))?.data, { name: "N" });
});

test("state-only commits are recognised", () => {
  assert.equal(isStateOnly([".project/a.json"]), true);
  assert.equal(isStateOnly([".project/a.json", "src/x.ts"]), false);
  assert.equal(isStateOnly([]), false);
});
