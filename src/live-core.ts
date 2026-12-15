// Pure helpers for the live preview page: argument summaries, event list, path safety, <base> injection.
// No network here, so the unit tests can run them. The Worker side is cloudflare/live.ts.

export type LiveEvent = {
  id: number;
  t: number;
  name: string;
  summary: string;
  status: "run" | "ok" | "err";
  ms?: number;
};

export type LiveOp = {
  op: "start" | "end";
  id: number;
  t: number;
  name: string;
  summary?: string;
  status?: "ok" | "err";
  ms?: number;
};

export const MAX_EVENTS = 200;

const SECRET_KEY = /key|token|secret|password|auth/i;
const SECRET_VALUE = /(ghp_|gho_|github_pat_|sk-|Bearer\s+)[A-Za-z0-9._-]+/g;
// Shown in this order; at most two parts per event.
const SHOW = ["path", "paths", "files", "changes", "file", "html_path", "command", "name", "job_id", "run", "ref", "branch", "action", "query", "title", "message", "commit_message"];

function oneLine(text: string, max: number): string {
  const flat = text.replace(/\s+/g, " ").trim();
  return flat.length > max ? `${flat.slice(0, max - 1)}…` : flat;
}

function short(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (Array.isArray(value)) {
    const names = value
      .map((v) => (typeof v === "string" ? v : v && typeof v === "object" && typeof (v as { path?: unknown }).path === "string" ? (v as { path: string }).path : ""))
      .filter(Boolean);
    return names.slice(0, 3).join(", ") + (names.length > 3 ? ` +${names.length - 3}` : "");
  }
  return "";
}

// One short line about what a tool call is doing. Secret-looking fields and values are never shown.
export function summarizeArgs(args: unknown, max = 90): string {
  if (!args || typeof args !== "object") return "";
  const rec = args as Record<string, unknown>;
  const parts: string[] = [];
  for (const k of SHOW) {
    if (!(k in rec) || SECRET_KEY.test(k)) continue;
    const v = oneLine(short(rec[k]), 60);
    if (!v) continue;
    parts.push(parts.length === 0 ? v : `${k}: ${v}`);
    if (parts.length >= 2) break;
  }
  if (parts.length === 0) {
    // Unknown tool: show the first short plain field so the line is not empty.
    for (const [k, v] of Object.entries(rec)) {
      if (SECRET_KEY.test(k) || (typeof v !== "string" && typeof v !== "number" && typeof v !== "boolean")) continue;
      const text = String(v);
      if (text.length > 300) continue;
      parts.push(`${k}: ${oneLine(text, 60)}`);
      break;
    }
  }
  return oneLine(parts.join(" | ").replace(SECRET_VALUE, "***"), max);
}

export function parseOp(raw: unknown): LiveOp | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Record<string, unknown>;
  if ((r.op !== "start" && r.op !== "end") || typeof r.id !== "number" || !Number.isFinite(r.id) || typeof r.name !== "string") return null;
  return {
    op: r.op as "start" | "end",
    id: r.id,
    t: typeof r.t === "number" ? r.t : Date.now(),
    name: r.name.slice(0, 60),
    summary: typeof r.summary === "string" ? r.summary.slice(0, 200) : undefined,
    status: r.status === "err" ? "err" : r.status === "ok" ? "ok" : undefined,
    ms: typeof r.ms === "number" ? r.ms : undefined,
  };
}

// Start and end of one call can arrive in any order (both are sent without waiting): the end always wins for status.
export function applyOp(list: LiveEvent[], op: LiveOp): { list: LiveEvent[]; event: LiveEvent } {
  const old = list.find((e) => e.id === op.id);
  const ended = op.op === "end";
  const event: LiveEvent = old
    ? { ...old, summary: old.summary || op.summary || "", ...(ended ? { status: op.status ?? "ok", ms: op.ms } : {}) }
    : { id: op.id, t: op.t, name: op.name, summary: op.summary ?? "", status: ended ? (op.status ?? "ok") : "run", ...(ended ? { ms: op.ms } : {}) };
  let next = old ? list.map((e) => (e.id === op.id ? event : e)) : [...list, event];
  if (next.length > MAX_EVENTS) next = next.slice(next.length - MAX_EVENTS);
  return { list: next, event };
}

// A repo path that is safe to serve: relative, no dot segments, no hidden files (.github, .env).
export function safePreviewPath(raw: string): string | null {
  let p: string;
  try {
    p = decodeURIComponent(raw);
  } catch {
    return null;
  }
  p = p.replace(/^\/+/, "");
  if (!p || p.length > 200 || p.includes("\\") || p.includes("\0")) return null;
  const parts = p.split("/");
  if (parts.some((s) => s === "" || s === "." || s === ".." || s.startsWith("."))) return null;
  return p;
}

const MIME: Record<string, string> = {
  html: "text/html; charset=utf-8", htm: "text/html; charset=utf-8",
  js: "text/javascript; charset=utf-8", mjs: "text/javascript; charset=utf-8",
  css: "text/css; charset=utf-8", json: "application/json", svg: "image/svg+xml",
  png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp",
  mp4: "video/mp4", webm: "video/webm", mp3: "audio/mpeg", wav: "audio/wav", glb: "model/gltf-binary",
  woff2: "font/woff2", woff: "font/woff", ttf: "font/ttf", txt: "text/plain; charset=utf-8", md: "text/plain; charset=utf-8",
};

export function mimeFor(path: string): string {
  const ext = path.slice(path.lastIndexOf(".") + 1).toLowerCase();
  return MIME[ext] ?? "application/octet-stream";
}

// Relative links in a previewed page (scripts, images) must resolve to the same folder in the repo.
export function injectBase(html: string, token: string, path: string): string {
  const dir = path.includes("/") ? path.slice(0, path.lastIndexOf("/") + 1) : "";
  const base = `<base href="/live/${token}/file/${dir.split("/").map(encodeURIComponent).join("/")}">`;
  return /<head[^>]*>/i.test(html) ? html.replace(/<head[^>]*>/i, (m) => `${m}${base}`) : `${base}${html}`;
}
