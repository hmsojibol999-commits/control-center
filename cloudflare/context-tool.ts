// Context-only mode. While CONTEXT_ONLY is true the server offers only the `context` tool.
// All other tool code is kept as it is. Set CONTEXT_ONLY to false to bring every tool back.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail, ghJson, seg, defRef, headSha, type RepoEnv } from "./repo-tools.js";
import { STATE_BRANCH } from "../src/project-store.js";

export const CONTEXT_ONLY: boolean = true;
const DIR = "agent-context";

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
async function list(env: RepoEnv): Promise<Item[]> {
  try {
    return (await ghJson<Item[]>(env, `/contents/${DIR}?ref=${STATE_BRANCH}`)).filter((i) => i.type === "file");
  } catch (e) {
    if (e instanceof Error && e.message.startsWith("GitHub 404")) return [];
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

export function buildContextServer(env: RepoEnv): McpServer {
  const server = new McpServer(
    { name: "docuvideo-remote", version: "1.6.0" },
    { instructions: "Only the context tool is on. Make videos in the chat's own sandbox. At the start use context load. Save after each finished scene (code, script, progress, next step). When the user accepts the finished video, use context clear." },
  );
  server.registerTool("context", {
    description: "Hand-off storage for the next agent. save: store a file by name (code, script, progress). load: no name lists files and shows progress.md; a name reads that file. clear: delete everything, only after the video is finished. Never save secrets.",
    inputSchema: {
      action: z.enum(["save", "load", "clear"]),
      name: z.string().regex(/^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$/).optional(),
      content: z.string().max(200000).optional(),
    },
  }, async ({ action, name, content }) => {
    try {
      const files = await list(env);
      if (action === "save") {
        if (!name || content === undefined) throw new Error("save needs name and content.");
        await ensureBranch(env);
        const old = files.find((f) => f.name === name);
        await ghJson(env, `/contents/${seg(`${DIR}/${name}`)}`, { method: "PUT", body: JSON.stringify({ message: `context: save ${name}`, branch: STATE_BRANCH, content: encode(content), sha: old?.sha }) });
        return ok(`Saved ${name} (${content.length} chars).`);
      }
      if (action === "load") {
        if (!files.length) return ok("Nothing saved.");
        const wanted = name ?? "progress.md";
        const names = `Files: ${files.map((f) => f.name).join(", ")}`;
        if (!files.some((f) => f.name === wanted)) return ok(name ? `No file ${name}. ${names}` : names);
        const file = await ghJson<{ content: string }>(env, `/contents/${seg(`${DIR}/${wanted}`)}?ref=${STATE_BRANCH}`);
        return ok(`${names}\n\n--- ${wanted} ---\n${decode(file.content)}`);
      }
      for (const f of files) {
        await ghJson(env, `/contents/${seg(`${DIR}/${f.name}`)}`, { method: "DELETE", body: JSON.stringify({ message: `context: remove ${f.name}`, branch: STATE_BRANCH, sha: f.sha }) });
      }
      return ok(`Cleared ${files.length} file(s).`);
    } catch (e) { return fail(e); }
  });
  return server;
}
