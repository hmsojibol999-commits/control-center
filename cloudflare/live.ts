// Live preview for Sajib's phone: one link (/live/<token>) that shows
//  - a preview of a file on the dev branch that reloads by itself,
//  - every tool call Claude makes in this MCP server (pushed over a WebSocket),
//  - recent GitHub Actions runs with step progress.
// The token is derived from MCP_API_KEY, so no new secret is needed. Nothing here writes to the repo.
import { gh, ghJson, headSha, seg, type RepoEnv } from "./repo-tools.js";
import { LIVE_PAGE } from "./live-page.js";
import { applyOp, injectBase, mimeFor, parseOp, safePreviewPath, summarizeArgs, type LiveEvent } from "../src/live-core.js";

export type LiveHubNs = {
  idFromName(name: string): unknown;
  get(id: unknown): { fetch(input: string | Request, init?: RequestInit): Promise<Response> };
};
export type LiveEmit = (body: Record<string, unknown>) => void;
export interface LiveEnv extends RepoEnv {
  MCP_API_KEY: string;
  LIVE?: LiveHubNs;
}

const NO_STORE = { "Cache-Control": "no-store" };
const json = (value: unknown) => Response.json(value, { headers: NO_STORE });

export async function liveToken(secret: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${secret}:docuvideo-live`));
  return Array.from(new Uint8Array(digest).slice(0, 12), (b) => b.toString(16).padStart(2, "0")).join("");
}

function sameText(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

// One Durable Object keeps the last events and pushes new ones to every open page (WebSocket hibernation: no cost while idle).
export class LiveHub {
  private state: any;
  constructor(state: any) {
    this.state = state;
  }

  private async load(): Promise<LiveEvent[]> {
    return (await this.state.storage.get("events")) ?? [];
  }

  private broadcast(message: unknown): void {
    const text = JSON.stringify(message);
    for (const ws of this.state.getWebSockets()) {
      try { ws.send(text); } catch { /* closed socket */ }
    }
  }

  async fetch(request: Request): Promise<Response> {
    const url = new URL(request.url);
    if (request.headers.get("Upgrade") === "websocket") {
      const Pair = (globalThis as any).WebSocketPair;
      const pair = new Pair();
      const client = pair[0];
      const server = pair[1];
      this.state.acceptWebSocket(server);
      server.send(JSON.stringify({ type: "hello", events: await this.load() }));
      return new Response(null, { status: 101, webSocket: client } as any);
    }
    if (request.method === "POST" && url.pathname === "/push") {
      const op = parseOp(await request.json().catch(() => null));
      if (!op) return new Response("bad event", { status: 400 });
      const { list, event } = applyOp(await this.load(), op);
      await this.state.storage.put("events", list);
      this.broadcast({ type: "event", event });
      return new Response("ok");
    }
    if (url.pathname === "/events") return json({ events: await this.load() });
    return new Response("Not found", { status: 404 });
  }

  webSocketMessage(ws: any, message: string | ArrayBuffer): void {
    if (message === "ping") { try { ws.send("pong"); } catch { /* closed */ } }
  }
  webSocketClose(ws: any, code: number): void {
    try { ws.close(code); } catch { /* already closed */ }
  }
  webSocketError(ws: any): void {
    try { ws.close(1011); } catch { /* already closed */ }
  }
}

// Sends an event to the hub without waiting for it, so a slow or broken hub never slows a real tool call.
export function liveEmitter(hub: LiveHubNs | undefined, wait: (p: Promise<unknown>) => void): LiveEmit {
  return (body) => {
    if (!hub) return;
    try {
      wait(hub.get(hub.idFromName("main")).fetch("https://live/push", { method: "POST", body: JSON.stringify(body) }).catch(() => undefined));
    } catch { /* never block the real work */ }
  };
}

// Wraps every tool of the server (call right after creating it, before the tools are registered).
export function wrapTools(server: any, emit: LiveEmit): void {
  const original = server.registerTool.bind(server);
  server.registerTool = (name: string, config: any, handler: (...args: any[]) => Promise<any>) =>
    original(name, config, async (...args: any[]) => {
      const id = Date.now() * 1000 + Math.floor(Math.random() * 1000);
      const t0 = Date.now();
      emit({ op: "start", id, t: t0, name, summary: summarizeArgs(config?.inputSchema ? args[0] : undefined) });
      try {
        const result = await handler(...args);
        emit({ op: "end", id, t: t0, name, status: result?.isError ? "err" : "ok", ms: Date.now() - t0 });
        return result;
      } catch (error) {
        emit({ op: "end", id, t: t0, name, status: "err", ms: Date.now() - t0 });
        throw error;
      }
    });
}

type RunRow = { id: number; name?: string; display_title?: string; status: string; conclusion: string | null; head_branch?: string; created_at: string; updated_at: string; html_url: string };
type JobRow = { steps?: Array<{ status: string }> };

let headCache: { at: number; sha: string } | null = null;
async function devHead(env: RepoEnv): Promise<string> {
  if (headCache && Date.now() - headCache.at < 2500) return headCache.sha;
  const sha = await headSha(env, "dev");
  headCache = { at: Date.now(), sha };
  return sha;
}

let runsCache: { at: number; body: unknown } | null = null;
async function runsSummary(env: RepoEnv): Promise<unknown> {
  if (runsCache && Date.now() - runsCache.at < 3500) return runsCache.body;
  const list = await ghJson<{ workflow_runs: RunRow[] }>(env, "/actions/runs?per_page=6");
  const runs = await Promise.all(
    list.workflow_runs.map(async (r) => {
      let done = 0;
      let total = 0;
      if (r.status !== "completed") {
        try {
          const jobs = await ghJson<{ jobs: JobRow[] }>(env, `/actions/runs/${r.id}/jobs?per_page=20`);
          for (const j of jobs.jobs) for (const s of j.steps ?? []) { total++; if (s.status === "completed") done++; }
        } catch { /* progress is optional */ }
      }
      return { id: r.id, title: r.display_title || r.name || "run", status: r.status, conclusion: r.conclusion, branch: r.head_branch ?? "", started: Date.parse(r.created_at), updated: Date.parse(r.updated_at), done, total, url: r.html_url };
    }),
  );
  const body = { runs };
  runsCache = { at: Date.now(), body };
  return body;
}

let listCache: { sha: string; files: string[] } | null = null;
async function htmlFiles(env: RepoEnv): Promise<string[]> {
  const sha = await devHead(env);
  if (listCache && listCache.sha === sha) return listCache.files;
  const tree = await ghJson<{ tree: Array<{ path: string; type: string }> }>(env, `/git/trees/${sha}?recursive=1`);
  const files = tree.tree.filter((x) => x.type === "blob" && /\.html?$/i.test(x.path) && /^(examples|projects|videos)\//.test(x.path)).map((x) => x.path).slice(0, 300);
  listCache = { sha, files };
  return files;
}

// Handles every /live... request. Returns null for other paths. A wrong or missing token gives a plain 404.
export async function handleLive(request: Request, env: LiveEnv, url: URL): Promise<Response | null> {
  if (url.pathname !== "/live" && !url.pathname.startsWith("/live/")) return null;
  if (!env.MCP_API_KEY) return new Response("Not found", { status: 404 });
  const m = url.pathname.match(/^\/live\/([a-f0-9]{24})(\/.*)?$/);
  const token = await liveToken(env.MCP_API_KEY);
  if (!m || !sameText(m[1], token)) return new Response("Not found", { status: 404 });
  const rest = m[2] ?? "";
  try {
    if (rest === "" || rest === "/") {
      return new Response(LIVE_PAGE.replaceAll("__TOKEN__", token), {
        headers: { "Content-Type": "text/html; charset=utf-8", ...NO_STORE, "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer" },
      });
    }
    if (rest === "/head") return json({ sha: await devHead(env) });
    if (rest === "/list") return json({ files: await htmlFiles(env) });
    if (rest === "/runs") return json(await runsSummary(env));
    if (rest === "/events" || rest === "/ws") {
      if (!env.LIVE) return rest === "/ws" ? new Response("Live hub is not configured", { status: 503 }) : json({ events: [] });
      const stub = env.LIVE.get(env.LIVE.idFromName("main"));
      return rest === "/ws" ? stub.fetch(request) : stub.fetch("https://live/events");
    }
    if (rest.startsWith("/file/")) {
      const rel = safePreviewPath(rest.slice("/file/".length));
      if (!rel) return new Response("Bad path", { status: 400 });
      const res = await gh(env, `/contents/${seg(rel)}?ref=dev`, {}, "application/vnd.github.raw");
      const type = mimeFor(rel);
      const headers = { "Content-Type": type, ...NO_STORE, "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff" };
      if (type.startsWith("text/html")) return new Response(injectBase(await res.text(), token, rel), { headers });
      return new Response(await res.arrayBuffer(), { headers });
    }
    return new Response("Not found", { status: 404 });
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    return new Response(message.includes("GitHub 404") ? "File not found on dev" : `Live error: ${message.slice(0, 200)}`, { status: message.includes("GitHub 404") ? 404 : 502, headers: NO_STORE });
  }
}
