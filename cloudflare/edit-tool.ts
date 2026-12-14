// edit_media: runs the editing engine (.github/workflows/edit-media.yml) on a user's PRIVATE media draft and reads the
// results back from the same draft (project video-editor-engine). Draft releases are private: nothing is public.
// Pure checks live in src/edit-flow.ts. Claude's guide: list_toolbox topic "skill:video-editing".
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { JOB_ID_RE, MEDIA_ID_RE, checkImport, checkStart, newMediaId, resultFiles } from "../src/edit-flow.js";
import { ok, fail, gh, ghJson, defRef, type RepoEnv } from "./repo-tools.js";

type Asset = { id: number; name: string; url: string; size: number };
type Release = { id: number; tag_name: string; draft: boolean; created_at: string; assets: Asset[] };
type Runs = { workflow_runs: { display_title?: string; status: string; conclusion: string | null; html_url: string }[] };

const TEXT_MAX = 8_000;
const IMAGE_MAX_BYTES = 800_000;
const IMAGE_MAX_COUNT = 6;

export function registerEditTool(
  server: McpServer, env: RepoEnv,
  readAsset: (apiUrl: string) => Promise<Uint8Array>, toBase64: (bytes: Uint8Array) => string,
): void {
  async function drafts(): Promise<Release[]> {
    const found: Release[] = [];
    for (let page = 1; page <= 5; page++) {
      const batch = await ghJson<Release[]>(env, `/releases?per_page=100&page=${page}`);
      found.push(...batch.filter((r) => r.draft && r.tag_name.startsWith("media-")));
      if (batch.length < 100) break;
    }
    return found;
  }
  async function draft(mediaId: string): Promise<Release> {
    if (!MEDIA_ID_RE.test(mediaId)) throw new Error("media_id must look like media-261213-ab12cd34ef56.");
    const rel = (await drafts()).find((r) => r.tag_name === mediaId);
    if (!rel) throw new Error(`No draft ${mediaId} (deleted or wrong id).`);
    return rel;
  }
  const readText = async (asset: Asset) => new TextDecoder().decode(await readAsset(asset.url));

  server.registerTool("edit_media", {
    description: "Edit the user's own photos/videos (private draft). Read skill:video-editing first. action: list|import|start|result|delete. import: payload {url: Drive link, name}.",
    inputSchema: { action: z.string(), mode: z.string().optional(), media_id: z.string().optional(), id: z.string().optional(), payload: z.string().max(60_000).optional() },
  }, async (args) => {
    try {
      if (args.action === "list") {
        const all = await drafts();
        if (!all.length) return ok("No media drafts. Import a Drive link: edit_media import (or Termux: termux_upload.sh).");
        return ok(all.map((r) => {
          const media = r.assets.filter((a) => !a.name.startsWith("result-"));
          const days = (Date.now() - Date.parse(r.created_at)) / 86_400_000;
          return `${r.tag_name}: ${media.map((a) => `${a.name} (${(a.size / 1e6).toFixed(1)} MB)`).join(", ") || "no files"}; ${r.assets.length - media.length} result files; ${days.toFixed(1)} days old`;
        }).join("\n"));
      }
      if (args.action === "import") {
        const req = checkImport(args.payload);
        const mediaId = newMediaId(new Date(), crypto.randomUUID().replaceAll("-", ""));
        const id = crypto.randomUUID().replaceAll("-", "");
        const ref = defRef(env);
        await gh(env, "/actions/workflows/edit-media.yml/dispatches", {
          method: "POST",
          body: JSON.stringify({ ref, inputs: { job_id: id, mode: "import", media_id: mediaId, payload: JSON.stringify(req), ref } }),
        });
        return ok(JSON.stringify({ status: "started", id, media_id: mediaId, hint: "The runner downloads the link into a new private draft. Then call edit_media result with this media_id and id (the draft shows up when the job ends). Then probe." }));
      }
      if (args.action === "start") {
        const req = checkStart(args);
        await draft(req.mediaId);
        const id = crypto.randomUUID().replaceAll("-", "");
        const ref = defRef(env);
        await gh(env, "/actions/workflows/edit-media.yml/dispatches", {
          method: "POST",
          body: JSON.stringify({ ref, inputs: { job_id: id, mode: req.mode, media_id: req.mediaId, payload: req.payload, ref } }),
        });
        return ok(JSON.stringify({ status: "started", id, hint: "probe about 2 min, transcribe 2-5, render depends on length. Then call edit_media result with media_id and this id." }));
      }
      if (args.action === "result") {
        const id = args.id ?? "";
        if (!JOB_ID_RE.test(id)) throw new Error("id must be the 32-character id that start returned.");
        const rel = await draft(args.media_id ?? "");
        const files = resultFiles(rel.assets.map((a) => a.name), id);
        const asset = (name: string) => rel.assets.find((a) => a.name === `result-${id}-${name}`);
        if (!files.status) {
          const runs = await ghJson<Runs>(env, "/actions/workflows/edit-media.yml/runs?per_page=10").catch(() => null);
          const run = runs?.workflow_runs.find((r) => r.display_title?.includes(id));
          if (run?.status === "completed") return ok(`The job ended (${run.conclusion}) without storing results: ${run.html_url}`);
          return ok(JSON.stringify({ status: run?.status ?? "queued", hint: "not finished; call edit_media result again in about a minute" }));
        }
        const status = JSON.parse(await readText(asset("status.json")!)) as { ok?: boolean; error?: string; mode?: string };
        if (!status.ok) return fail(new Error(`The ${status.mode ?? "edit"} job failed: ${status.error ?? "no reason stored"}`));
        const images: { type: "image"; data: string; mimeType: string }[] = [];
        for (const name of files.images.slice(0, IMAGE_MAX_COUNT)) {
          const a = asset(name)!;
          if (a.size <= IMAGE_MAX_BYTES) images.push({ type: "image", data: toBase64(await readAsset(a.url)), mimeType: "image/jpeg" });
        }
        const parts: string[] = [];
        for (const name of files.texts) parts.push(`--- ${name}\n${(await readText(asset(name)!)).slice(0, TEXT_MAX)}`);
        if (files.others.length) {
          parts.push(`Files kept in the private draft (not shown here): ${files.others.map((n) => `result-${id}-${n} (${((asset(n)?.size ?? 0) / 1e6).toFixed(1)} MB)`).join(", ")}. The user downloads one with: bash termux_get.sh ${rel.tag_name} <file name>`);
        }
        return { content: [...images, { type: "text" as const, text: parts.join("\n\n") || "The job finished and stored no text." }] };
      }
      if (args.action === "delete") {
        const rel = await draft(args.media_id ?? "");
        await gh(env, `/releases/${rel.id}`, { method: "DELETE" });
        return ok(`Deleted ${rel.tag_name} with its media and results.`);
      }
      throw new Error("action must be list, import, start, result or delete.");
    } catch (error) {
      return fail(error);
    }
  });
}
