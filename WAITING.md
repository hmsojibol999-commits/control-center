# WAITING (অপেক্ষার নোটবুক)

Projects the user plans but has NOT started. Not tasks, not running. The user picks one from here and says start; only then an agent calls `project_start`.
Rule for agents: when the user says he will do a project, add its name and one line here. Do not start it. Do not delete or rewrite his lines (see RULES.md 3b).

## Waiting

- Kaggle GPU rendering for frames (earlier plan, tasks 7-8). Paused by the user: a GPU probe stayed queued over 20 min on 2026-12-13, speed not measured. Source: HANDOFF.md, CAPABILITIES.md C.
- `later-upload-and-web-testing`: let a file from the user's phone reach the MCP, and test web pages that need voice. Planned earlier. Source: GAPS.md, HANDOFF.md.
- `voice-research`: research Claude's voice (added by the user 2026-12-13; next project, not started). User's intent: we build our own voice ourselves, not depend on others' voice models.
- `skills-addition`: STARTED 2026-12-13 (project skills-addition, project_start done). Remove this line when the project is done.
- `live-preview`: add a live preview (added by the user 2026-12-13; next project, not started).

- `capcut-upgrade`: CapCut-like powers in the edit engine; plan written in `EDIT_UPGRADE_PLAN.md`, waiting for the user's yes and phase (2026-12-14).

## Note

- Only these two were found in the repo files (checked 2026-12-13). Other projects the user listed elsewhere are not here yet (not verified): he will tell them and an agent adds them.
- Small tool shortcomings stay in `GAPS.md`, not here.
