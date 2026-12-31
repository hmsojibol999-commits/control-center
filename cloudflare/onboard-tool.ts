// repo_onboard: one call replaces creating dev, adding ci.yml, writing the context note and the registry line.
// run_command dispatches claude-exec.yml from the DEFAULT branch of the target repo, so that file must be there.
// Touching a default branch is ask-first (some repos autodeploy), so it only happens with exec_on_main.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { WORK_BRANCH } from "../src/guard.js";
import { checksFor, ciTemplate, contextSkeleton, detectStack, registryAdd } from "../src/onboard-lib.js";
import { defRef, fail, ghJson, headSha, ok, rawFile, seg, EXEC_WORKFLOW, type RepoEnv } from "./repo-tools.js";
import type { ToolEvent } from "./project-tools.js";

const EXEC_PATH = `.github/workflows/${EXEC_WORKFLOW}`;
const CI_PATH = ".github/workflows/ci.yml";

type Tree = { tree: Array<{ path: string; type: string }> };

async function blobPaths(env: RepoEnv, branch: string): Promise<string[]> {
  const data = await ghJson<Tree>(env, `/git/trees/${encodeURIComponent(branch)}?recursive=1`);
  return data.tree.filter((x) => x.type === "blob").map((x) => x.path);
}

// One commit with several files on one branch.
async function commitMany(env: RepoEnv, branch: string, message: string, files: Array<{ path: string; content: string }>): Promise<string> {
  const parentSha = await headSha(env, branch);
  const parent = await ghJson<{ tree: { sha: string } }>(env, `/git/commits/${parentSha}`);
  const tree = await ghJson<{ sha: string }>(env, "/git/trees", {
    method: "POST",
    body: JSON.stringify({ base_tree: parent.tree.sha, tree: files.map((f) => ({ path: f.path, mode: "100644", type: "blob", content: f.content })) }),
  });
  const commit = await ghJson<{ sha: string }>(env, "/git/commits", { method: "POST", body: JSON.stringify({ message, tree: tree.sha, parents: [parentSha] }) });
  await ghJson(env, `/git/refs/heads/${seg(branch)}`, { method: "PATCH", body: JSON.stringify({ sha: commit.sha }) });
  return commit.sha.slice(0, 7);
}

export function registerOnboardTool(server: McpServer, env: RepoEnv, onEvent?: (event: ToolEvent) => Promise<string | void>): void {
  server.registerTool("repo_onboard", {
    description: "Onboard another repo: dev branch, ci.yml, context note, registry line. exec_on_main adds claude-exec.yml to its default branch (ask first).",
    inputSchema: {
      repo: z.string().regex(/^[\w.-]{1,100}$/),
      type: z.enum(["app", "game", "video"]),
      role: z.string().min(1).max(200).describe("what it is, stack"),
      exec_on_main: z.boolean().default(false),
    },
  }, async ({ repo, type, role, exec_on_main }) => {
    try {
      if (/^\.+$/.test(repo) || repo.toLowerCase() === env.GH_REPO.toLowerCase()) throw new Error("Pick another repo; the engine repo is already set up.");
      const t: RepoEnv = { ...env, GH_REPO: repo };
      const info = await ghJson<{ default_branch: string; archived: boolean; private?: boolean }>(t, "");
      if (info.archived) throw new Error(`${repo} is archived.`);
      const def = info.default_branch;
      const out: string[] = [`${repo}: default branch ${def}`];

      // 1) dev branch
      let hasDev = true;
      try { await headSha(t, WORK_BRANCH); } catch (e) {
        if (!/GitHub 404/.test(e instanceof Error ? e.message : String(e))) throw e;
        hasDev = false;
      }
      if (!hasDev) {
        await ghJson(t, "/git/refs", { method: "POST", body: JSON.stringify({ ref: `refs/heads/${WORK_BRANCH}`, sha: await headSha(t, def) }) });
      }
      out.push(`dev: ${hasDev ? "already there" : `created from ${def}`}`);

      // 2) ci.yml on dev, only if missing and the stack is known
      const devPaths = await blobPaths(t, WORK_BRANCH);
      const stack = detectStack(devPaths);
      if (devPaths.includes(CI_PATH)) out.push("ci.yml: already there, kept");
      else if (stack) {
        const sha = await commitMany(t, WORK_BRANCH, "onboard: add ci.yml", [{ path: CI_PATH, content: ciTemplate(stack, def) }]);
        out.push(`ci.yml: added on dev (${stack}), commit ${sha}`);
      } else out.push("ci.yml: not added (no requirements.txt, pyproject.toml or package.json at the top). Android, Flutter and Godot repos use their own workflow.");

      // 3) claude-exec.yml on the default branch (run_command needs it there)
      const defPaths = await blobPaths(t, def);
      if (defPaths.includes(EXEC_PATH)) out.push(`${def}: claude-exec.yml already there`);
      else if (exec_on_main) {
        const sha = await commitMany(t, def, "onboard: add claude-exec.yml (run_command needs it on the default branch)", [{ path: EXEC_PATH, content: await rawFile(env, EXEC_PATH, defRef(env)) }]);
        out.push(`${def}: claude-exec.yml added, commit ${sha}`);
      } else out.push(`${def}: claude-exec.yml MISSING, run_command will not work yet. Ask Sajib (it touches ${def}), then call again with exec_on_main:true.`);

      // 4) context note and registry line in the engine repo, on dev. The engine repo is public,
      // so a private repository is not described there.
      if (info.private !== false) out.push("context and registry: skipped (private repo, public engine repo)");
      else {
        const checks = checksFor(stack);
        const regText = await rawFile(env, "registry/repos.json", WORK_BRANCH);
        const nextReg = registryAdd(regText, repo, { types: ["core", type], role, checks });
        const ctxPath = `context/${repo}.md`;
        const ctxThere = await rawFile(env, ctxPath, WORK_BRANCH).then(() => true, () => false);
        const files: Array<{ path: string; content: string }> = [];
        if (nextReg) files.push({ path: "registry/repos.json", content: nextReg });
        if (!ctxThere) files.push({ path: ctxPath, content: contextSkeleton(repo, type, role, checks) });
        if (files.length) {
          const sha = await commitMany(env, WORK_BRANCH, `onboard: ${repo} (${type}) context and registry`, files);
          out.push(`${env.GH_REPO}@dev ${sha}: ${files.map((f) => f.path).join(", ")}`);
        } else out.push("context and registry: already there");
      }

      await onEvent?.({ op: "repo_onboard", detail: type, target: t });
      return ok(out.join("\n"));
    } catch (e) { return fail(e); }
  });
}
