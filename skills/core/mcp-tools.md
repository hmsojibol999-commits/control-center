# mcp-tools
Use when: Adding or changing a tool of this MCP server.

=== FULL ===
MCP TOOLS.
Add a tool only if it replaces two or more calls. Tool text costs tokens in chats: keep names clear and descriptions short; put long guidance in list_toolbox or a doc. budget.test.ts must stay green.
Inputs: a zod schema with limits and safe defaults. Outputs: short summary and ids, details on request.
Errors: say what failed and what to do next.
Safety: never return or log secrets; keep main locked and destructive actions explicit.
This server uses @modelcontextprotocol/sdk v1: do not migrate unasked.
After the change: check, then ship only with the user's yes; he refreshes the connector.
