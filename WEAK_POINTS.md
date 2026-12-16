# CLAUDE WEAK POINTS (ক্লাউডের উইক পয়েন্ট)

The weaknesses of Claude itself, noticed while working. NOT missing tools: those go to `GAPS.md` (sure future projects). These are not projects: the user fills them slowly, step by step.

Rule for agents: when you notice your OWN weakness during work (you guessed, forgot something, misread the user, over-did a change, lost the thread, claimed more than you tested, repeated an old mistake), add ONE short line here in the same turn: date, what happened, what to do next time. Read this file at the start so you do not repeat them. Do not delete or rewrite old lines.

## Lines

- 2026-12-14: queried command_result with a made-up all-zero job id (returned a meaningless 'queued'). Next time: wait for run_command to return the real id before calling command_result.
- 2026-12-13: wrote the old text of a tool description from memory in an edit; it did not match and the edit failed (nothing broke). Next time: copy exact old text from a fresh read before editing.
- 2026-12-13: checkpointed after every tiny step; the user wants medium chunks (about 70% of one go), not tiny steps and not one huge block. Next time: checkpoint per meaningful chunk, and before long runs or when a limit may hit.
- 2026-12-13: edited a test file with string replaces written for the wrong quoting; leftovers broke the test and the commit was already pushed. Next time: read the exact lines first, run the test before the commit_message (or commit only after PASS).
- 2026-12-14: wrote the first fx test with a pass rule I had not checked (outside frames identical); it reported 75 false differences. Next time: measure the baseline first (re-encode alone gave 40 dB), then write the pass rule.
- 2026-12-14: two slips in task 22: added a parameter named `info` to a function that already had a local `info` (KeyError, caught by the test), and left stray quote lines at the end of a shell test. Next time: search the function for the new name before adding it, and run `bash -n` on a new script before the real run (done the second time).
- 2026-12-14: a doc edit replaced a markdown heading (`## Capabilities`) because the old text was the heading itself; caught right after, fixed in the next commit. Next time: put the new text AFTER an anchor line and keep the anchor in new_str, or read the diff of the result.
- 2026-12-14: padded a short job id with zeros and queried it (returned a meaningless 'queued'). Next time: take the full 32-hex id from the actions list.
- 2026-12-14: started a new chat not knowing which tools exist: edit_media, repo_commit and command_result were deferred and I found them only after several tool_search tries; Sajib had to remind me. Next time: tool_search the DocuVideo tool names at once (project 'media-io-and-briefing' task 2 builds a POWERS.md for this).
- 2026-12-14: a CAPABILITIES edit replaced the anchor sentence with a new bullet, so the bullet joined the old line and the sentence was lost (fixed next commit). Next time: keep the anchor in new_str and start the new bullet with a newline; read the diff.
- 2026-12-14: wrote fx power values for a real-clip plan without reading the ranges in edit_run.py (two failed jobs, power 1 and 0.3). Next time: repo_search the plan limits before writing a plan. Also doubted a note id as made up before checking the actions list (it was real).
- 2026-12-16: earlier reports said 'check PASS incl. unit tests fx-motion/diagram/light/cut', but package.json `test` lists files by name and no fx-*.test was in it, so they never ran (4 were failing: float 0.9999.., negative r, 2 wrong test lines). Fixed in 9f1ca80. Next time: after adding a test file, confirm it is in the package.json test list and that the test count went up.
- 2026-12-15: task 7 test page had 29 figures in a 4-column grid (8 rows x 365 px) on a 1920 px canvas, so the last poses were cut off, and the first preview was not checked for that. Next time: count items x cell size against the canvas before the preview, and confirm the last item is in the frame.
