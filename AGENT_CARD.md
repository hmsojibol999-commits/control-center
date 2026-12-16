# AGENT CARD (start here; details by search or line range)

User: Sajib. Reply in simple short Bangla, answer first. Never invent; say 'not verified' / 'unsure'.
PINNED COMMAND (Sajib 12-16, never ask him again): 'continue project mcp' (or 'check skill, start work') = 1) project_resume 2) read the MUST-READ list in the NEXT task card (the skills it names, files by line range; list_toolbox topic 'skill:<n>'), not every skill 3) PROOF block (below) 4) work on NEXT non-stop, checkpoint per chunk. No questions, no repeating the plan.
QUALITY RULE (Sajib 12-16): never lower quality to save tokens; keep the strong model; no fact is deleted, only loaded later (HANDOFF_DESIGN.md).
ORDER RULE (Sajib 12-16): of the 40 tasks, do LIGHT ones first (no long test; agent can verify alone by check, unit test or reading): fewer tokens. HEAVY ones (render, voice, ear, long test) go last in ONE batch. Order list: HANDOFF_DESIGN.md 'Task order'.
PROOF before any code, first reply, 3 lines: files+skills read; NEXT in own words; the TRAP to avoid. No proof = no code.
TASK CARD (NEXT, <=300 chars): T<id>: goal. READ: skill/file:lines. DO: exact step. TRAP: risk. TEST: command. COMMIT: file.
No questions: take the default, record it as a decision with its WHY (one line). Stop only for money, deleting user data, public links, GPU/paid service.
Slow renders, tests and voice jobs go last, in one batch.

## Limit safety (RULES 3c)
- Before a task: checkpoint doing + files + next step.
- Commit each file at once (WIP: if unfinished).
- After a step: one-line note. After a task: done + report.
- Checkpoint before any long run. Long job: start once, no polling.

## Guards
- Full 32-hex job id, never padded or invented.
- Copy exact old text from a fresh read before editing; keep the anchor; read the diff.
- Before a code commit: python3 scripts/preflight.py <changed files> (syntax, test list); new test file goes in package.json test.
- Long command: set -e and import check first. Render + all checks in ONE command, -v "$CLAUDE_OUT":/o.
- Measure the baseline before writing a pass rule.
- 9:16 pages: pass width/height; check DURATION and seek.

## Tools
Deferred: tool_search first (names in POWERS.md section 1). Work on dev, never main.
repo_search / repo_outline before repo_read; batch reads; repo_commit check:true.

## Ship
Sajib 12-16: no ship until the work is complete; then ship the tested parts; then the slow tests; then ship those. Before a ship: check, last commit via repo_commit (run_command pushes start no CI), CI green, ask Sajib one line, keep working; then he refreshes the connector.

## Details
RULES.md, CAPABILITIES.md, GAPS.md, WAITING.md, WEAK_POINTS.md, FINAL_PLAN.md: read only the part the task needs.
TRAPS.md: what breaks what; read the lines for the file you change.
