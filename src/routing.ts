// Which repository and which project an action belongs to. No network here.
import { MAIN } from "./policy.js";

export type RepoRef = { account: string; repo: string };
export type IndexEntry = { status: string; repos: RepoRef[] };
export type Index = Record<string, IndexEntry>;

export const refText = (r: RepoRef): string => `${r.account}/${r.repo}`;
export const sameRepo = (a: RepoRef, b: RepoRef): boolean => a.account === b.account && a.repo.toLowerCase() === b.repo.toLowerCase();
export const isBound = (repos: RepoRef[], r: RepoRef): boolean => repos.some((x) => sameRepo(x, r));

export function parseRepoRef(text: string, mainOwner: string): RepoRef {
  const m = text.trim().match(/^([A-Za-z0-9_-]+)\/([A-Za-z0-9._-]{1,100})$/);
  if (m) {
    const [, account, repo] = m;
    if (/^(MAIN|GH_TOKEN_\w+)$/.test(account)) return { account, repo };
    if (account.toLowerCase() === mainOwner.toLowerCase()) return { account: MAIN, repo };
  }
  throw new Error(`Give the repository as ACCOUNT/name, e.g. MAIN/control-center or GH_TOKEN_2/name. Got "${text}".`);
}

// Records made before projects named a repository (mapping from the P4 design, section 6).
const main = (repo: string): RepoRef => ({ account: MAIN, repo });
const LEGACY_BINDINGS: Record<string, RepoRef[]> = {
  "builder-library": [main("control-center")],
  "client-dev-telegram-bot": [main("devbridge-bot")],
  "cover-stock-update": [main("cover-stock")],
  "creative-engine-upgrade": [main("control-center")],
  "master-ecosystem-organization": [main("control-center")],
  "polishing": [main("control-center")],
  "serious-update-note": [main("cartoon-assets"), main("control-center")],
  "video-channel-memory": [main("control-center"), main("english_short_video_maker")],
};
export const bindingsOf = (id: string, repos?: RepoRef[]): RepoRef[] => (repos?.length ? repos : LEGACY_BINDINGS[id] ?? []);

// Used only when the same project name already belongs to another repository.
export const scopedId = (slug: string, r: RepoRef): string => `${slug}--${r.account}--${r.repo}`.toLowerCase();

// Without an explicit project, a write is attributed only when exactly one open project uses that repository.
export function pickProject(index: Index, target: RepoRef): { id?: string; why: string } {
  const open = Object.entries(index)
    .filter(([, e]) => (e.status === "active" || e.status === "planning") && isBound(e.repos, target))
    .map(([id]) => id).sort();
  if (open.length === 1) return { id: open[0], why: "" };
  return { why: open.length ? `${open.length} open projects use ${refText(target)}; pass project (${open.join(", ")})` : `no open project uses ${refText(target)}` };
}

// Unfinished work of a project lives on wip/<project>, so the branch name says which project it is.
export const WORK_PREFIX = "wip/";
export const workBranch = (slug: string): string => `${WORK_PREFIX}${slug}`;
export const projectOfBranch = (branch?: string): string | undefined => branch?.match(/^wip\/([a-z0-9-]{1,60})$/)?.[1];

export type RepoEvent = { op: string; ref?: string; branch?: string; detail?: string };

// The state branch is public. For a private repository (or unknown visibility) only the operation,
// the short commit or job id and GitHub's numeric repository id are written: no name, branch or text.
export function eventText(e: RepoEvent, target: RepoRef, meta: { id?: number; private?: boolean } | null): string {
  const head = e.ref ? `${e.op} ${e.ref}` : e.op;
  if (!meta || meta.private !== false) return `${head} on repo#${meta?.id ?? "?"}`;
  return `${head} on ${refText(target)}${e.branch ? `@${e.branch}` : ""}${e.detail ? `: ${e.detail}` : ""}`;
}
