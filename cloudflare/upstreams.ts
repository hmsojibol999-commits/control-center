// Allowlist for the MCP gateway (upstream_list / upstream_call). The caller passes only a name, never a URL.
// Entry: name, url (https only), keyEnv = Worker secret holding an API key (optional), header = header name for that key
// (default: Authorization: Bearer). Add a server only after it is tested (task 21).
import type { Upstream } from "../src/gateway.js";

export const UPSTREAMS: Upstream[] = [
  // URL and no-key access NOT verified yet (task 21 tests it).
  { name: "cf-docs", url: "https://docs.mcp.cloudflare.com/mcp" },
];
