# Audit report (incremental)

## WP1: project write/resume path (2026-12-30)
Source: cloudflare/project-tools.ts on dev (dev head at read time: 0b84306). cloudflare/worker.ts seen only as search hits.

### Confirmed by code
1. Input limits (lines 243-283): goal 2000; plan 6000; report 1500; session_notes 25 x 300; tasks 40 at start, 200 chars each; add_tasks 20 per call; decision 300; next 300; note 200; name 100.
2. Silent loss: log keeps 40 entries of 200 chars (lines 47-50); decisions keep the last 30 (line 301).
3. report, plan and session_notes are replaced, so a shorter save overwrites a fuller one (lines 292, 306, 312). Older versions remain only in claude-state git history.
4. status=done deletes the project state file (lines 103-115, 315-317).
5. One global pointer projects/_active.json. Set by project_start (262), checkpoint with name (319), resume with name (343).
6. autoLog writes to whatever project is active (lines 133-139); callers in worker.ts lines 282, 478-489.
7. State has no repository field (lines 26-32). last_sha is always control-center dev (lines 129-131, 287, 313), and resume shows control-center commits and CI (lines 166-177).
8. resume takes only name (slug) and commits; no repository argument (lines 327-330). Slug = slugify(name), cut at 60 (lines 44-46).
9. Output is shortened: PROFILE 2500, AGENT_CARD 2600, POWERS 2600 chars; last 10 decisions, last 3 log lines; done tasks 60 chars (lines 148-164, 188, 203, 235).

### Observed this session
- project_resume output cut PROFILE mid-word.
- Resuming cover-stock-update (another repo's project) showed control-center commits and 'No code changes since last checkpoint'.
- cover-stock build activity appears in that project's log while it was active.

### Not verified
- Files over 1 MB: GitHub docs say the contents endpoint returns full features only up to 1 MB; 1-100 MB needs the raw or object media type (https://docs.github.com/en/rest/repos/contents). readJson (lines 64-72) decodes the content field, so a state file above 1 MB would likely fail to load. ghJson headers not inspected; not tested.
- The reported 22,000-character failure: not reproduced and not traced.
- Worker / MCP transport limits.
- setActive has no conflict retry (lines 98-101); concurrent effect not tested.

### Proposed (not decided)
Explicit repository + project arguments instead of the global pointer; append-only records with large text in separate files referenced by a manifest.
