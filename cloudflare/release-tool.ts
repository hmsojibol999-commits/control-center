// gh_releases: READ-ONLY view of the repository's releases and their files (no write, no delete).
// Made to see temp releases (analyze-<id>, exec-<id>) without a token on the runner.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail, gh, ghJson, type RepoEnv } from "./repo-tools.js";
import { formatReleases, TEXT_ASSET, type RelInfo } from "../src/release-view.js";

type Release = RelInfo & { assets: Array<RelInfo["assets"][number] & { url: string }> };
const MAX_TEXT = 12_000;

export function registerReleaseTool(server: McpServer, env: RepoEnv, readAsset: (apiUrl: string) => Promise<Uint8Array>): void {
  server.registerTool("gh_releases", {
    description: "Read-only: list releases and their files (name, size, state), or read one small text file. tag = one release; prefix = filter (analyze-, exec-). Never writes.",
    inputSchema: {
      tag: z.string().max(200).optional().describe("Exact release tag, e.g. analyze-<32 hex>"),
      prefix: z.string().max(100).optional().describe("Only tags starting with this"),
      limit: z.number().int().min(1).max(50).optional().describe("Newest N (default 20)"),
      file: z.string().max(200).optional().describe("With tag: read this text file (json/txt/md/log/csv) up to 12000 chars"),
      body: z.boolean().optional().describe("Also show release notes (cut to 600 chars)"),
    },
  }, async ({ tag, prefix, limit, file, body }) => {
    try {
      if (file && !tag) return fail("file needs tag");
      if (tag) {
        const rel = await ghJson<Release>(env, `/releases/tags/${encodeURIComponent(tag)}`);
        if (!file) return ok(formatReleases([rel], body ? 600 : 0));
        if (!TEXT_ASSET.test(file)) return fail("only text files (json, txt, md, log, csv, srt, vtt) can be read");
        const asset = rel.assets.find((a) => a.name === file);
        if (!asset) return fail(`no file ${file} in ${tag}; files: ${rel.assets.map((a) => a.name).join(", ") || "none"}`);
        const text = new TextDecoder().decode(await readAsset(asset.url));
        return ok(text.length > MAX_TEXT ? `${text.slice(0, MAX_TEXT)}\n…[cut ${text.length - MAX_TEXT} chars]` : text);
      }
      const want = limit ?? 20;
      const found: Release[] = [];
      for (let page = 1; page <= 5 && found.length < want; page++) {
        const rows = (await (await gh(env, `/releases?per_page=100&page=${page}`)).json()) as Release[];
        for (const r of rows) if (!prefix || r.tag_name.startsWith(prefix)) found.push(r);
        if (rows.length < 100) break;
      }
      return ok(formatReleases(found.slice(0, want), body ? 600 : 0));
    } catch (e) { return fail(e); }
  });
}
