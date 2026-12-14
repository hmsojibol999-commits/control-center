# POWERS (read at chat start; project_resume shows the top part)

All DocuVideo tools are DEFERRED: call `tool_search` first, then use them. Parameter names come only from the tool_search result.

## 1. Load at once (verified 2026-12-14)

- `tool_search "DocuVideo project resume"` -> project_resume, project_start, project_checkpoint
- `tool_search "edit_media command_result check ship"` -> edit_media, run_command, check, command_result, repo_commit, ship, analyze_media
- `tool_search "repo_commit commit files to dev"` -> run_command, repo_commit, gh_commit, gh_read, gh_tree
- `tool_search "render_html make_video wait_render list_toolbox screenshot find_asset"` -> those 6 + make_image, check_render
- Read repo files: `gh_read` repo=video_generator ref=dev (up to 10 files). `repo_read` was NOT found by tool_search; `repo_outline`, `repo_search` load with query "repo_read repo_commit repo_search repo_outline".
- Not yet loaded by any query (names only, not verified): actions, kaggle, repo_git, repo_tree, gh_repos, gh_create_repo, get_html_prompt, list_presets.

## 2. What each does

- Memory: project_resume (first, always), project_start, project_checkpoint.
- Repo: gh_read / repo_search / repo_outline / gh_tree (read), repo_commit (write to dev; check:true also tests), check, ship (dev -> main only when CI passed; then Sajib refreshes the connector).
- Run anything: run_command (bash on a runner, then command_result with wait_seconds max 50; grep/tail/head read the full log).
- Videos: render_html (HTML animation + voice), make_video (stock footage), wait_render / check_render, make_image, find_asset, screenshot, list_toolbox (read once before writing a video; topic skills / skill:video-editing).
- User's own clip: edit_media (action list|start|result|delete; modes probe, transcribe, render, share = PUBLIC tap link, ask first). Read `list_toolbox` topic `skill:video-editing` first.
- Check output: analyze_media (full 32-hex job_id or public url; always after a render).

## 3. Pitfalls (all seen)

- Big video from the phone: `edit_media` action `import`, payload `{"url":"<Drive link, Anyone with the link>","name":"clip.mp4"}` -> returns media_id + id; then `edit_media result` (draft shows when the job ends, 1-2 min), then probe. Chat attachments cannot reach the MCP. (import: after ship + connector refresh)
- edit_media ids: drafts AND published `media-...` releases work (after ship). Two releases with one tag give a clear error naming both; delete the extra on GitHub. Delete works only on drafts.
- fx power ranges: punch 0.01-0.5, shake 1-80, glitch 1-40. Read edit_run.py limits before a plan.
- Subs font has no Latin glyphs (English words show boxes); `texts` are fine.
- Short job ids fail: use the full 32-hex id from the actions list. Never pad with zeros.
- run_command that prints nothing can show 'Publish output 400' although the commit is pushed.
- A new session never redoes committed work; trust CAPABILITIES.md section A.
