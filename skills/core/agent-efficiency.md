# agent-efficiency
Use when: Saving tokens and surviving the usage limit during long work.

=== FULL ===
AGENT EFFICIENCY.
Read less: repo_outline and repo_search first, then line ranges. Batch up to 10 files in one repo_read.
Call less: repo_commit with check:true. Put render, checks and frame sheet in ONE run_command (the runner is fresh each time).
Wait less: a long render or job is started once; keep the id, do not poll in a loop.
Survive the limit: checkpoint before a long run and after each meaningful chunk, with exact files, job ids and the next step. Commit code the moment it is written.
Reply short: answer first, only what the user needs.
