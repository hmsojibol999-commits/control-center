// Tool lock + video context.
// Every tool stays registered. While the mode is "video" (the default) only `context` runs; the others refuse.
// `context` unlock / lock switches the mode, so no code edit is needed.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail, ghJson, seg, defRef, headSha, type RepoEnv } from "./repo-tools.js";
import { STATE_BRANCH } from "../src/project-store.js";

const DIR = "agent-context";
const LOCK = "agent-lock.json";
const PAGE = 60000;
const LOCKED = "Locked: video mode. Only the context tool is allowed. If the user asks to use the other tools, call context action unlock.";

export const CONTEXT_RULES = "FIRST call context load: it shows the mode. In video mode (default) use only the context tool, make videos in the chat sandbox, and ignore the project rules that follow.";

type Item = { name: string; sha: string; type: string };

function encode(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}
function decode(text: string): string {
  return new TextDecoder().decode(Uint8Array.from(atob(text.replace(/\s/g, "")), (c) => c.charCodeAt(0)));
}
const missing = (e: unknown) => e instanceof Error && e.message.startsWith("GitHub 404");
// The blob API returns files of any practical size (the contents API stops at 1 MB).
async function blob(env: RepoEnv, sha: string): Promise<string> {
  return decode((await ghJson<{ content: string }>(env, `/git/blobs/${sha}`)).content);
}
async function list(env: RepoEnv): Promise<Item[]> {
  try {
    return (await ghJson<Item[]>(env, `/contents/${DIR}?ref=${STATE_BRANCH}`)).filter((i) => i.type === "file");
  } catch (e) {
    if (missing(e)) return [];
    throw e;
  }
}
async function ensureBranch(env: RepoEnv): Promise<void> {
  try {
    await headSha(env, STATE_BRANCH);
  } catch {
    const sha = await headSha(env, defRef(env));
    await ghJson(env, "/git/refs", { method: "POST", body: JSON.stringify({ ref: `refs/heads/${STATE_BRANCH}`, sha }) });
  }
}
async function put(env: RepoEnv, path: string, text: string, sha: string | undefined): Promise<void> {
  await ensureBranch(env);
  await ghJson(env, `/contents/${seg(path)}`, { method: "PUT", body: JSON.stringify({ message: `context: ${path}`, branch: STATE_BRANCH, content: encode(text), sha }) });
}
async function readLock(env: RepoEnv): Promise<{ mode: string; sha?: string }> {
  try {
    const f = await ghJson<{ content: string; sha: string }>(env, `/contents/${LOCK}?ref=${STATE_BRANCH}`);
    return { mode: (JSON.parse(decode(f.content)) as { mode: string }).mode, sha: f.sha };
  } catch (e) {
    if (missing(e)) return { mode: "video" };
    throw e;
  }
}

// Call before any tool is registered. An unreadable lock counts as locked.
export function lockTools(server: McpServer, env: RepoEnv): void {
  type Handler = (...args: unknown[]) => unknown;
  const target = server as unknown as { registerTool: (name: string, config: unknown, handler: Handler) => unknown };
  const register = target.registerTool.bind(server);
  target.registerTool = (name, config, handler) => register(name, config, name === "context" ? handler : async (...args: unknown[]) => {
    const mode = await readLock(env).then((l) => l.mode, () => "video");
    return mode === "code" ? handler(...args) : { content: [{ type: "text", text: LOCKED }], isError: true };
  });
}

export function registerContextTool(server: McpServer, env: RepoEnv): void {
  server.registerTool("context", {
    description: "Video hand-off memory, no size limit. Files: plan.md (full plan: style, type, reference, features), progress.md (all work, code, what passed, next step), session.md (what the user said), plus code files. save (append:true adds to the end, for long files). load: no name lists files and shows progress.md; offset reads further. Save after each step and before a limit. When the video is done ASK the user, and only after yes: clear. unlock / lock: allow or block the other tools, only on the user's order. No secrets.",
    inputSchema: {
      action: z.enum(["save", "load", "clear", "unlock", "lock"]),
      name: z.string().regex(/^[A-Za-z0-9][A-Za-z0-9._-]*$/).optional(),
      content: z.string().optional(),
      append: z.boolean().optional(),
      offset: z.number().int().min(0).optional(),
    },
  }, async ({ action, name, content, append, offset }) => {
    try {
      if (action === "unlock" || action === "lock") {
        const mode = action === "unlock" ? "code" : "video";
        const lock = await readLock(env);
        await put(env, LOCK, JSON.stringify({ mode }), lock.sha);
        return ok(`Mode is now ${mode}.`);
      }
      const files = await list(env);
      if (action === "save") {
        if (!name || content === undefined) throw new Error("save needs name and content.");
        const old = files.find((f) => f.name === name);
        const text = append && old ? (await blob(env, old.sha)) + content : content;
        await put(env, `${DIR}/${name}`, text, old?.sha);
        return ok(`Saved ${name} (${text.length} chars).`);
      }
      if (action === "load") {
        const head = `Mode: ${(await readLock(env)).mode}. Files: ${files.map((f) => f.name).join(", ") || "none"}`;
        const wanted = name ?? "progress.md";
        const file = files.find((f) => f.name === wanted);
        if (!file) return ok(head);
        const text = await blob(env, file.sha);
        const from = offset ?? 0;
        const more = from + PAGE < text.length ? `\n[more: load ${wanted} with offset ${from + PAGE}]` : "";
        return ok(`${head}\n\n--- ${wanted} ---\n${text.slice(from, from + PAGE)}${more}`);
      }
      for (const f of files) {
        await ghJson(env, `/contents/${seg(`${DIR}/${f.name}`)}`, { method: "DELETE", body: JSON.stringify({ message: `context: remove ${f.name}`, branch: STATE_BRANCH, sha: f.sha }) });
      }
      return ok(`Cleared ${files.length} file(s).`);
    } catch (e) { return fail(e); }
  });
}
