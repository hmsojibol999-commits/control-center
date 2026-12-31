// Central safety rules for every GitHub write the Worker makes. No network here, so tests cover all of it.
// The rules are bundled with the Worker: they change only when new code is deployed, not by a dev commit.
import { shortBranch } from "./guard.js";

// An account is "MAIN" or the secret name of an extra account ("GH_TOKEN_2").
export const MAIN = "MAIN";
export const STATE_BRANCH = "claude-state";

export const READ_ONLY: ReadonlyArray<{ account: string; repo: string; why: string }> = [
  { account: "GH_TOKEN_2", repo: "SYRVEXA", why: "duplicate of MAIN/Syrvexa-Core" },
  { account: "GH_TOKEN_2", repo: "Movie-series-bot", why: "duplicate of MAIN/Syrvexa-Movie-series-Downloader-Bot" },
  { account: MAIN, repo: "video-engine", why: "unused, preserved" },
];

// Accounts where the default branch is the live one (the written rule: work on dev, ship to main).
// Extra accounts have no verified branch policy, so their default branch stays writable.
const LIVE_DEFAULT_ACCOUNTS = [MAIN];

// Set only by the code path that is allowed to do the special write.
export type Grant = "state" | "ship" | "onboard";
export type Effect = { branch?: string; usesDefault?: boolean; delete?: boolean };

export class PolicyError extends Error {
  constructor(message: string) {
    super(`Refused: ${message}`);
    this.name = "PolicyError";
  }
}

export function assertNotReadOnly(account: string, repo: string): void {
  const hit = READ_ONLY.find((r) => r.account === account && r.repo.toLowerCase() === repo.toLowerCase());
  if (hit) throw new PolicyError(`${account}/${hit.repo} is read-only here (${hit.why}).`);
}

// What a GitHub write request changes. null = a write this code does not know, which is refused.
export function effectOf(method: string, rest: string, body: unknown): Effect | null {
  let b: { ref?: unknown; branch?: unknown; base?: unknown; inputs?: { commit_message?: unknown; ref?: unknown } } = {};
  if (typeof body === "string") { try { b = JSON.parse(body) ?? {}; } catch { b = {}; } }
  const is = (m: string, re: RegExp) => method === m && re.test(rest);
  const head = rest.match(/^\/git\/refs\/heads\/(.+)$/);
  if (head && (method === "PATCH" || method === "DELETE")) {
    return { branch: head[1].split("/").map(decodeURIComponent).join("/"), delete: method === "DELETE" };
  }
  if (is("POST", /^\/git\/refs$/)) {
    const ref = String(b.ref ?? "");
    if (ref.startsWith("refs/heads/")) return { branch: ref.slice(11) };
    return ref.startsWith("refs/tags/") ? {} : null;
  }
  if ((method === "PUT" || method === "DELETE") && rest.startsWith("/contents/")) {
    return b.branch ? { branch: String(b.branch) } : { usesDefault: true };
  }
  if (is("POST", /^\/merges$/)) return { branch: String(b.base ?? "") };
  if (is("POST", /^\/actions\/workflows\/[^/]+\/dispatches$/)) {
    // The runner job commits and pushes when commit_message is set.
    return rest.includes("/claude-exec.yml/") && b.inputs?.commit_message ? { branch: String(b.inputs.ref ?? "") } : {};
  }
  if (is("POST", /^\/git\/(blobs|trees|commits)$/) || is("DELETE", /^\/git\/refs\/tags\//)
    || is("POST", /^\/actions\/runs\/\d+\/(cancel|rerun-failed-jobs)$/)
    || is("DELETE", /^\/releases\/(assets\/)?\d+$/) || is("POST", /^\/releases\/\d+\/assets$/)) return {};
  return null;
}

export function decide(account: string, repo: string, defaultBranch: string, effect: Effect, grant?: Grant): void {
  assertNotReadOnly(account, repo);
  const branch = effect.usesDefault ? defaultBranch : effect.branch === undefined ? undefined : shortBranch(effect.branch);
  if (branch === undefined) return;
  if (!branch) throw new PolicyError("cannot tell which branch this writes.");
  if (branch === STATE_BRANCH) {
    if (grant === "state" && !effect.delete) return;
    throw new PolicyError(`${STATE_BRANCH} holds project progress; only the project tools write it.`);
  }
  if (branch !== defaultBranch) return;
  if (effect.delete) throw new PolicyError(`${branch} is the default branch and cannot be deleted.`);
  if (LIVE_DEFAULT_ACCOUNTS.includes(account) && grant !== "ship" && grant !== "onboard") {
    throw new PolicyError(`${branch} is the live branch of ${account}/${repo}. Commit to a work branch such as dev, then use ship.`);
  }
}
