// The one door for GitHub writes. Every tool's write request passes through guardedFetch.
import { MAIN, PolicyError, assertNotReadOnly, decide, effectOf, type Effect, type Grant } from "../src/policy.js";

export interface GuardEnv {
  GH_TOKEN: string;
  GH_OWNER: string;
  GH_REPO: string;
  ACCOUNT?: string; // set for extra accounts; missing = MAIN
  GRANT?: Grant;
}

type Meta = { id?: number; name: string; private: boolean; default_branch: string };
const cache = new Map<string, { at: number; meta: Meta }>();
export function clearRepoMeta(): void { cache.clear(); }

// Name, visibility and default branch as GitHub reports them now (kept for 60 s).
export async function repoMeta(env: GuardEnv, owner = env.GH_OWNER, repo = env.GH_REPO): Promise<Meta | null> {
  const key = `${env.ACCOUNT ?? MAIN}/${owner}/${repo}`.toLowerCase();
  const hit = cache.get(key);
  if (hit && Date.now() - hit.at < 60_000) return hit.meta;
  const response = await fetch(`https://api.github.com/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`, {
    headers: { Accept: "application/vnd.github+json", Authorization: `Bearer ${env.GH_TOKEN}`, "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "docuvideo-mcp-worker" },
  });
  if (!response.ok) return null;
  const meta = (await response.json()) as Meta;
  if (!meta.default_branch) return null;
  cache.set(key, { at: Date.now(), meta });
  return meta;
}

async function assertEffect(env: GuardEnv, owner: string, repo: string, effect: Effect): Promise<void> {
  const account = env.ACCOUNT ?? MAIN;
  assertNotReadOnly(account, repo);
  const meta = await repoMeta(env, owner, repo);
  if (!meta) throw new PolicyError(`could not verify ${account}/${repo} on GitHub, nothing was written.`);
  // meta.name is GitHub's own spelling, so a renamed or differently cased request is checked too.
  decide(account, meta.name ?? repo, meta.default_branch, effect, env.GRANT);
}

// Early checks, for a clear message before a tool starts. guardedFetch enforces the same rules again.
export const assertRepoWritable = (env: GuardEnv): void => assertNotReadOnly(env.ACCOUNT ?? MAIN, env.GH_REPO);
export const assertBranch = (env: GuardEnv, branch: string): Promise<void> => assertEffect(env, env.GH_OWNER, env.GH_REPO, { branch });

export async function guardedFetch(env: GuardEnv, url: string, init: RequestInit = {}): Promise<Response> {
  const method = (init.method ?? "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    const u = new URL(url); // normalised the same way fetch sends it
    if (u.hostname !== "api.github.com" && u.hostname !== "uploads.github.com") throw new PolicyError(`unexpected host ${u.hostname}.`);
    if (!(method === "POST" && u.pathname === "/user/repos")) { // creating a new repository
      const m = u.pathname.match(/^\/repos\/([^/]+)\/([^/]+)(\/.*)?$/);
      if (!m) throw new PolicyError(`unknown write ${method} ${u.pathname}.`);
      const owner = decodeURIComponent(m[1]);
      const repo = decodeURIComponent(m[2]);
      assertNotReadOnly(env.ACCOUNT ?? MAIN, repo);
      const effect = effectOf(method, m[3] ?? "", init.body);
      if (!effect) throw new PolicyError(`unknown write ${method} ${m[3] ?? "/"}.`);
      await assertEffect(env, owner, repo, effect);
    }
  }
  return fetch(url, init);
}
