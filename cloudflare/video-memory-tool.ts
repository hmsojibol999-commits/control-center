// video_memory: the video channel's own memory, apart from development projects (never touches projects/_active).
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { applyVideo, emptyChannel, type Channel } from "../src/video-memory-lib.js";
import { readJson, writeJson, VIDEO_STATE } from "./project-tools.js";
import { ok, fail, type RepoEnv } from "./repo-tools.js";

export function registerVideoMemoryTool(server: McpServer, env: RepoEnv): void {
  const text = z.string().min(1).max(200);
  server.registerTool("video_memory", {
    description: "Video channel memory. get first for any video; start(title,items,better) reserves words/grammar; save(next); done(improve); drop; check(items); prefer(add style the user likes/dislikes, channel). Non-channel video: random:true (temporary, removed at done).",
    inputSchema: {
      action: z.enum(["get", "check", "start", "save", "done", "drop", "prefer"]),
      random: z.boolean().optional(),
      title: text.optional(),
      items: z.array(z.object({ type: z.string().max(20), value: text })).max(30).optional(),
      next: text.optional(),
      job_id: z.string().max(32).optional(),
      better: text.optional(),
      improve: text.optional(),
      channel: text.optional(),
      add: z.array(text).max(10).optional(),
      remove: z.array(text).max(10).optional(),
    },
  }, async (a) => {
    try {
      for (let attempt = 0; ; attempt++) {
        const cur = await readJson<Channel>(env, VIDEO_STATE);
        const state = cur?.data ?? emptyChannel();
        const result = applyVideo(state, a, new Date().toISOString().slice(0, 10));
        if (!result.changed) return ok(result.text);
        try {
          await writeJson(env, VIDEO_STATE, state, cur?.sha, `video: ${a.action}`);
          return ok(result.text);
        } catch (e) {
          if (attempt >= 2 || !(e instanceof Error && /GitHub (409|422)/.test(e.message))) throw e;
        }
      }
    } catch (e) { return fail(e); }
  });
}
