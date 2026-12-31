// Account-wide GitHub tools for the DocuVideo MCP Worker.
// Work on every repository owned by GH_OWNER (not only this one): list, create,
// read, commit, and run GitHub Actions. There are NO delete tools on purpose;
// deleting a repository or changing sensitive settings stays a manual step.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { fail, ok, seg, type RepoEnv } from "./repo-tools.js";
import type { ToolEvent } from "./project-tools.js";

const API = "https://api.github.com";
const API_VERSION = "2022-11-28";
const NAME_RE = /^[A-Za-z0-9._-]{1,100}$/;

async function call(env: RepoEnv, endpoint: string, init: RequestInit = {}, accept = "application/vnd.github+json"): Promise<Response> {
  const response = await fetch(`${API}${endpoint}`, {
    ...init,
    headers: {
      Accept: accept,
      Authorization: `Bearer ${env.GH_TOKEN}`,
      "X-GitHub-Api-Version": API_VERSION,
      "User-Agent": "docuvideo-mcp-worker",
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    },
  });
  if (!response.ok) {
    const body = await response.text();
    let detail = body;
    try { detail = (JSON.parse(body) as { message?: string }).message ?? body; } catch { /* keep text */ }
    throw new Error(`GitHub ${response.status} on ${endpoint.split("?")[0]}: ${detail.slice(0, 300)}`);
  }
  return response;
}

async function json<T>(env: RepoEnv, endpoint: string, init: RequestInit = {}): Promise<T> {
  const text = await (await call(env, endpoint, init)).text();
  return (text ? JSON.parse(text) : undefined) as T;
}

// Extra accounts: every Worker secret named GH_TOKEN_<anything>. The username is asked
// from GitHub, so adding an account needs only a new secret, no code change.
const logins = new Map<string, string>();

async function extraAccounts(main: RepoEnv): Promise<Array<{ key: string; token: string; login: string }>> {
  const vars = main as unknown as Record<string, unknown>;
  const keys = Object.keys(vars).filter((k) => /^GH_TOKEN_\w+$/.test(k) && typeof vars[k] === "string" && vars[k]).sort();
  return Promise.all(keys.map(async (key) => {
    const token = vars[key] as string;
    try {
      let login = logins.get(token);
      if (!login) {
        login = (await json<{ login: string }>({ ...main, GH_TOKEN: token }, "/user")).login;
        logins.set(token, login);
      }
      return { key, token, login };
    } catch {
      return { key, token, login: "" }; // a bad or expired token must not break the others
    }
  }));
}

function describeAccounts(list: Array<{ key: string; login: string }>): string {
  return list.map((a) => (a.login ? `${a.login} (${a.key})` : `${a.key}: token not working`)).join(", ") || "none";
}

// No account means the main one. GH_REPO is emptied for others: the main-branch lock is only for this project.
async function accountEnv(main: RepoEnv, account?: string): Promise<RepoEnv> {
  if (!account || account.toLowerCase() === main.GH_OWNER.toLowerCase()) return main;
  const list = await extraAccounts(main);
  const hit = list.find((a) => a.login.toLowerCase() === account.toLowerCase());
  if (!hit) throw new Error(`Unknown account: ${account}. Extra accounts: ${describeAccounts(list)}`);
  return { ...main, GH_TOKEN: hit.token, GH_OWNER: hit.login, GH_REPO: "", ACCOUNT: hit.key };
}

function repoBase(env: RepoEnv, repo: string): string {
  if (!NAME_RE.test(repo)) throw new Error(`Bad repository name: ${repo}`);
  return `/repos/${encodeURIComponent(env.GH_OWNER)}/${encodeURIComponent(repo)}`;
}

async function defaultBranch(env: RepoEnv, repo: string): Promise<string> {
  return (await json<{ default_branch: string }>(env, repoBase(env, repo))).default_branch;
}

// This project's own main branch stays locked here, like in repo_commit.
function assertBranchWritable(env: RepoEnv, repo: string, branch: string): void {
  if (repo.toLowerCase() === env.GH_REPO.toLowerCase() && branch === (env.GH_REF || "main")) {
    throw new Error(`${branch} of ${repo} is locked. Commit to dev and use ship.`);
  }
}

function checkPath(path: string): string {
  const clean = path.replace(/^\/+/, "");
  const parts = clean.split("/");
  if (!clean || parts.some((p) => p === ".." || p === "") || parts[0] === ".git") throw new Error(`Bad path: ${path}`);
  return clean;
}

type Repo = { name: string; private: boolean; fork: boolean; archived: boolean; default_branch: string; updated_at: string };
type Run = { id: number; name?: string; display_title?: string; status: string; conclusion: string | null; head_branch: string | null; html_url: string; created_at: string };

export function registerAccountTools(server: McpServer, main: RepoEnv, onEvent?: (event: ToolEvent) => Promise<string | void>): void {
  const owner = main.GH_OWNER;
  const accountField = z.string().optional();
  const repoField = z.string().regex(NAME_RE).describe("Repo name, no owner.");

  server.registerTool("gh_repos", {
    description: `List every repository owned by ${owner} (public and private) with the total count. Also shows extra accounts for the account arg.`,
    inputSchema: { account: accountField },
  }, async ({ account }) => {
    try {
      const env = await accountEnv(main, account);
      const all: Repo[] = [];
      for (let page = 1; page <= 10; page++) {
        const batch = await json<Repo[]>(env, `/user/repos?affiliation=owner&per_page=100&sort=updated&page=${page}`);
        all.push(...batch);
        if (batch.length < 100) break;
      }
      const priv = all.filter((r) => r.private).length;
      const lines = all.map((r) => `${r.name} | ${r.private ? "private" : "public"} | ${r.default_branch} | ${r.updated_at.slice(0, 10)}${r.fork ? " | fork" : ""}${r.archived ? " | archived" : ""}`);
      return ok(`${all.length} repositories (${priv} private, ${all.length - priv} public)\n${lines.join("\n")}\nExtra accounts: ${describeAccounts(await extraAccounts(main))}`);
    } catch (e) { return fail(e); }
  });

  server.registerTool("gh_create_repo", {
    description: "New repo; private, with README.",
    inputSchema: {
      account: accountField,
      name: repoField,
      description: z.string().max(350).optional(),
      private: z.boolean().default(true),
      auto_init: z.boolean().default(true),
    },
  }, async ({ account, name, description, private: isPrivate, auto_init }) => {
    try {
      const env = await accountEnv(main, account);
      const me = await json<{ login: string }>(env, "/user");
      if (me.login.toLowerCase() !== env.GH_OWNER.toLowerCase()) throw new Error(`The token belongs to ${me.login}, not ${env.GH_OWNER}.`);
      const created = await json<{ full_name: string; html_url: string; private: boolean; default_branch: string }>(env, "/user/repos", {
        method: "POST",
        body: JSON.stringify({ name, description, private: isPrivate, auto_init }),
      });
      return ok(`Created ${created.full_name} (${created.private ? "private" : "public"}), default branch ${created.default_branch}\n${created.html_url}`);
    } catch (e) { return fail(e); }
  });

  server.registerTool("gh_tree", {
    description: `List files in a repository of ${owner} (path + size). Optional path prefix.`,
    inputSchema: {
      account: accountField,
      repo: repoField,
      path: z.string().max(300).optional(),
      ref: z.string().max(200).optional(),
      limit: z.number().int().min(1).max(2000).default(400),
    },
  }, async ({ account, repo, path, ref, limit }) => {
    try {
      const env = await accountEnv(main, account);
      const r = ref || (await defaultBranch(env, repo));
      const data = await json<{ tree: Array<{ path: string; type: string; size?: number }> }>(env, `${repoBase(env, repo)}/git/trees/${encodeURIComponent(r)}?recursive=1`);
      const prefix = (path ?? "").replace(/^\/+/, "");
      const files = data.tree.filter((t) => t.type === "blob" && t.path.startsWith(prefix));
      const shown = files.slice(0, limit).map((t) => `${t.path} ${t.size ?? 0}`);
      return ok(`${files.length} files in ${repo}@${r}${files.length > limit ? ` (showing ${limit})` : ""}\n${shown.join("\n")}`);
    } catch (e) { return fail(e); }
  });

  server.registerTool("gh_read", {
    description: "Read up to 10 files; start/end = lines.",
    inputSchema: {
      account: accountField,
      repo: repoField,
      files: z.array(z.object({
        path: z.string().min(1).max(300),
        start: z.number().int().min(1).optional(),
        end: z.number().int().min(1).optional(),
      })).min(1).max(10),
      ref: z.string().max(200).optional(),
    },
  }, async ({ account, repo, files, ref }) => {
    try {
      const env = await accountEnv(main, account);
      const r = ref || (await defaultBranch(env, repo));
      const texts = await Promise.all(files.map(async (f) => {
        try {
          const clean = checkPath(f.path);
          const text = await (await call(env, `${repoBase(env, repo)}/contents/${seg(clean)}?ref=${encodeURIComponent(r)}`, {}, "application/vnd.github.raw")).text();
          const all = text.split("\n");
          const s = f.start ?? 1;
          const e = Math.min(f.end ?? all.length, all.length);
          return `=== ${clean} lines ${s}-${e} of ${all.length}\n${all.slice(s - 1, e).join("\n")}`;
        } catch (err) {
          return `=== ${f.path}\n(error: ${err instanceof Error ? err.message : err})`;
        }
      }));
      return ok(texts.join("\n\n"));
    } catch (e) { return fail(e); }
  });

  server.registerTool("gh_commit", {
    description: "One commit: content or delete:true per file.",
    inputSchema: {
      account: accountField,
      repo: repoField,
      message: z.string().min(1).max(500),
      branch: z.string().max(200).optional(),
      changes: z.array(z.object({
        path: z.string().min(1).max(300),
        content: z.string().optional(),
        delete: z.boolean().optional(),
      })).min(1).max(40),
    },
  }, async ({ account, repo, message, branch, changes }) => {
    try {
      const env = await accountEnv(main, account);
      const b = branch || (await defaultBranch(env, repo));
      assertBranchWritable(env, repo, b);
      const base = repoBase(env, repo);
      const tree = changes.map((c) => {
        const path = checkPath(c.path);
        if (c.delete && c.content !== undefined) throw new Error(`${path}: give content or delete, not both`);
        if (c.delete) return { path, mode: "100644", type: "blob", sha: null };
        if (c.content === undefined) throw new Error(`${path}: needs content or delete:true`);
        return { path, mode: "100644", type: "blob", content: c.content };
      });
      const head = await json<{ object: { sha: string } }>(env, `${base}/git/ref/heads/${seg(b)}`);
      const parent = await json<{ tree: { sha: string } }>(env, `${base}/git/commits/${head.object.sha}`);
      const newTree = await json<{ sha: string }>(env, `${base}/git/trees`, { method: "POST", body: JSON.stringify({ base_tree: parent.tree.sha, tree }) });
      const commit = await json<{ sha: string }>(env, `${base}/git/commits`, { method: "POST", body: JSON.stringify({ message, tree: newTree.sha, parents: [head.object.sha] }) });
      await json(env, `${base}/git/refs/heads/${seg(b)}`, { method: "PATCH", body: JSON.stringify({ sha: commit.sha }) });
      const note = await onEvent?.({ op: "gh_commit", ref: commit.sha.slice(0, 7), branch: b, detail: message.slice(0, 80), target: { ...env, GH_REPO: repo } });
      return ok(`Committed ${commit.sha.slice(0, 7)} to ${repo}@${b} (${changes.length} file${changes.length === 1 ? "" : "s"})${note ? `\n${note}` : ""}`);
    } catch (e) { return fail(e); }
  });

  server.registerTool("gh_runs", {
    description: `List recent GitHub Actions runs of a repository of ${owner}.`,
    inputSchema: {
      account: accountField,
      repo: repoField,
      branch: z.string().max(200).optional(),
      limit: z.number().int().min(1).max(30).default(10),
    },
  }, async ({ account, repo, branch, limit }) => {
    try {
      const env = await accountEnv(main, account);
      const q = `per_page=${limit}${branch ? `&branch=${encodeURIComponent(branch)}` : ""}`;
      const data = await json<{ workflow_runs: Run[] }>(env, `${repoBase(env, repo)}/actions/runs?${q}`);
      const lines = data.workflow_runs.map((r) => `${r.id} | ${r.display_title ?? r.name ?? ""} | ${r.status}/${r.conclusion ?? "-"} | ${r.head_branch ?? ""} | ${r.created_at.slice(0, 16)} | ${r.html_url}`);
      return ok(lines.length ? lines.join("\n") : "No runs.");
    } catch (e) { return fail(e); }
  });

  server.registerTool("gh_run_workflow", {
    description: `Start a workflow (workflow_dispatch) in a repository of ${owner}.`,
    inputSchema: {
      account: accountField,
      repo: repoField,
      workflow: z.string().min(1).max(200).describe("Workflow file name, e.g. ci.yml"),
      ref: z.string().max(200).optional(),
      inputs: z.record(z.string()).optional(),
    },
  }, async ({ account, repo, workflow, ref, inputs }) => {
    try {
      const env = await accountEnv(main, account);
      const r = ref || (await defaultBranch(env, repo));
      await call(env, `${repoBase(env, repo)}/actions/workflows/${encodeURIComponent(workflow)}/dispatches`, {
        method: "POST",
        body: JSON.stringify({ ref: r, ...(inputs ? { inputs } : {}) }),
      });
      await onEvent?.({ op: "gh_run_workflow", branch: r, detail: workflow, target: { ...env, GH_REPO: repo } });
      return ok(`Started ${workflow} on ${repo}@${r}. Use gh_runs to follow it.`);
    } catch (e) { return fail(e); }
  });
}
