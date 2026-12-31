// Marks the tools that never write (GitHub or any store), so a client can tell reading from changing.
// Set in one place to keep the tool definitions small. Add a name only after reading its handler.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";

export const READ_ONLY_TOOLS: ReadonlySet<string> = new Set([
  "repo_tree", "repo_read", "repo_search", "repo_outline", "gh_repos", "gh_tree", "gh_read", "gh_runs", "gh_releases",
  "project_resume", "check_render", "list_presets", "list_toolbox", "get_html_prompt", "upstream_list", "find_asset",
]);

// Call before the tools are registered.
export function applyToolHints(server: McpServer): void {
  const register = server.registerTool.bind(server) as (name: string, config: object, handler: unknown) => unknown;
  (server as unknown as { registerTool: typeof register }).registerTool = (name, config, handler) =>
    register(name, READ_ONLY_TOOLS.has(name) ? { ...config, annotations: { readOnlyHint: true } } : config, handler);
}
