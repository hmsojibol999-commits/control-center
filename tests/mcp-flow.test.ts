// The complete development workflow through a real MCP client and server, with GitHub faked.
import assert from "node:assert/strict";
import test from "node:test";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { registerAccountTools } from "../cloudflare/account-tools.js";
import { registerDevTools } from "../cloudflare/dev-tools.js";
import { clearRepoMeta } from "../cloudflare/github-guard.js";
import { registerOnboardTool } from "../cloudflare/onboard-tool.js";
import { autoLog, registerProjectTools } from "../cloudflare/project-tools.js";
import { registerRepoTools } from "../cloudflare/repo-tools.js";
import { applyToolHints } from "../cloudflare/tool-hints.js";
import { FakeGitHub } from "./fake-github.js";

const env = { GH_TOKEN: "t0", GH_OWNER: "owner", GH_REPO: "control-center", GH_REF: "main", GH_TOKEN_2: "t2" };
const ENGINE = "owner/control-center";

async function setup() {
  const hub = new FakeGitHub();
  globalThis.fetch = hub.fetch as typeof fetch;
  clearRepoMeta();
  hub.addRepo(ENGINE, { branches: ["dev", "claude-state"], files: { "a.txt": "one\n", "registry/repos.json": "{}" } });
  const server = new McpServer({ name: "t", version: "1" });
  applyToolHints(server);
  const log = (e: Parameters<typeof autoLog>[1]) => autoLog(env, e);
  registerRepoTools(server, env, log);
  registerDevTools(server, env, log);
  registerProjectTools(server, env);
  registerAccountTools(server, env, log);
  registerOnboardTool(server, env, log);
  const client = new Client({ name: "c", version: "1" });
  const [a, b] = InMemoryTransport.createLinkedPair();
  await Promise.all([server.connect(a), client.connect(b)]);
  const call = async (name: string, args: Record<string, unknown>, refused = false): Promise<string> => {
    const r = (await client.callTool({ name, arguments: args })) as { isError?: boolean; content: Array<{ text?: string }> };
    const text = r.content.map((c) => c.text ?? "").join("\n");
    assert.equal(!!r.isError, refused, `${name}: ${text}`);
    return text;
  };
  const state = (slug: string) => JSON.parse(hub.files(ENGINE, "claude-state")[`projects/${slug}.json`]) as { log: string[] };
  const logs = (slug: string) => state(slug).log.join("\n");
  const start = async (name: string) => {
    await call("project_start", { name, goal: "g", plan: "p", tasks: ["t"] });
    await call("project_checkpoint", { name, status: "active" });
  };
  const bind = (slug: string, repo: string, account = "MAIN") => {
    const files = hub.files(ENGINE, "claude-state");
    files[`projects/${slug}.json`] = JSON.stringify({ ...JSON.parse(files[`projects/${slug}.json`]), repos: [{ account, repo }] });
  };
  const change = (content: string) => [{ path: "a.txt", content }];
  return { hub, client, call, logs, start, bind, change };
}

test("one command: work branch, commit, check, merge, CI, checkpoint, resume", async () => {
  const { hub, call, logs, start, change } = await setup();
  await start("demo");
  const done = await call("repo_commit", { branch: "wip/demo", message: "add two", changes: change("two\n") });
  assert.ok(!done.includes("Not logged"), done);
  assert.match(logs("demo"), /commit \w{7} on MAIN\/control-center@wip\/demo: add two/);
  assert.equal(hub.files(ENGINE, "dev")["a.txt"], "one\n");
  const job = JSON.parse(await call("check", { ref: "wip/demo", wait_seconds: 0 })) as { job_id: string };
  assert.match(await call("command_result", { job_id: job.job_id, wait_seconds: 0 }), /success/);
  await call("repo_git", { action: "show", sha: "wip/demo" });
  assert.match(await call("project_resume", { name: "demo" }), /wip\/demo @ \w{7}: 1 commits not in dev[\s\S]*a\.txt/);
  await call("repo_git", { action: "merge", base: "dev", head: "wip/demo" });
  assert.equal(hub.files(ENGINE, "dev")["a.txt"], "two\n");
  assert.match(await call("gh_runs", { repo: "control-center", branch: "dev" }), /success/);
  await call("project_checkpoint", { name: "demo", done: [1], next: "report" });
  assert.match(await call("project_resume", { name: "demo" }), /already in dev/);
});

test("project_resume writes nothing and checkpoint needs a name", async () => {
  const { hub, call, start } = await setup();
  await start("first");
  await start("second");
  hub.writes = [];
  await call("project_resume", { name: "first" });
  await call("project_resume", {});
  assert.match(await call("project_checkpoint", { next: "x" }, true), /pass name.*first.*second/);
  assert.deepEqual(hub.writes, []);
  assert.equal(JSON.parse(hub.files(ENGINE, "claude-state")["projects/_active.json"]).slug, "second");
});

test("logs follow the repository and branch, never the pointer", async () => {
  const { hub, call, logs, start, bind, change } = await setup();
  hub.addRepo("owner/other-app", { branches: ["dev"] });
  await start("owns-app");
  bind("owns-app", "other-app");
  await start("pointer");
  await call("repo_commit", { repo: "other-app", message: "m1", changes: change("2") });
  assert.match(logs("owns-app"), /m1/);
  assert.equal(logs("pointer"), "");
  assert.match(await call("repo_commit", { message: "m2", changes: change("3") }), /Not logged/);
  assert.equal(logs("pointer"), "");
});

test("private repository details never reach the state branch logs", async () => {
  const { hub, call, logs, start, bind, change } = await setup();
  hub.addRepo("owner/hidden-app", { private: true, branches: ["dev"] });
  await start("secretwork");
  bind("secretwork", "hidden-app");
  const repo = "hidden-app";
  await call("repo_commit", { repo, message: "MARK1", branch: "MARK2", create_branch_from: "dev", changes: change("2") });
  await call("gh_commit", { repo, message: "MARK3", branch: "dev", changes: change("3") });
  await call("run_command", { repo, command: "echo MARK4", ref: "dev" });
  await call("gh_run_workflow", { repo, workflow: "MARK5.yml" });
  const text = logs("secretwork");
  for (const word of ["gh_commit", "commit", "run_command", "gh_run_workflow"]) assert.ok(text.includes(word), word);
  assert.doesNotMatch(text, /MARK|hidden-app/);
});

test("unknown visibility is treated as private", async () => {
  const { hub, call, logs, start, change } = await setup();
  await start("demo");
  hub.metaDown = true;
  await call("repo_commit", { branch: "wip/demo", message: "MARK", changes: change("2") });
  assert.match(logs("demo"), /on repo#\?/);
  assert.doesNotMatch(logs("demo"), /MARK/);
});

test("onboarding a private repository writes nothing about it to the engine repo", async () => {
  const { hub, call } = await setup();
  hub.addRepo("owner/hidden-app", { private: true, files: { "package.json": "{}" } });
  const before = JSON.stringify(hub.files(ENGINE, "dev"));
  assert.match(await call("repo_onboard", { repo: "hidden-app", type: "app", role: "MARK" }), /skipped \(private/);
  assert.equal(JSON.stringify(hub.files(ENGINE, "dev")), before);
});

test("extra accounts stay writable and main stays protected", async () => {
  const { hub, call, change } = await setup();
  hub.addRepo("other/tool", { branches: ["dev"] });
  await call("gh_commit", { account: "other", repo: "tool", branch: "dev", message: "m", changes: change("2") });
  await call("repo_commit", { branch: "main", message: "m", changes: change("2") }, true);
  await call("gh_commit", { repo: "control-center", branch: "main", message: "m", changes: change("2") }, true);
  await call("ship", {}, true);
  assert.equal(hub.files(ENGINE, "main")["a.txt"], "one\n");
});

test("only non-writing tools are marked read-only", async () => {
  const { client } = await setup();
  const { tools } = await client.listTools();
  const hint = (name: string) => tools.find((t) => t.name === name)?.annotations?.readOnlyHint === true;
  assert.ok(hint("project_resume") && hint("repo_read"));
  for (const name of ["repo_commit", "check", "command_result", "repo_git", "actions", "project_checkpoint"]) assert.ok(!hint(name), name);
});
