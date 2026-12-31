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

## WP2-A: cloudflare/repo-tools.ts (2026-12-30)
Source: dev, all 638 lines read. Not inspected: worker.ts, src/guard.ts, src/trim-output.ts, src/run-times.ts. Nothing was executed.
Type: A = limit or behavior chosen in this code; E = external platform; A+E = both. Status: C = confirmed by reading code; I = inferred from code plus platform behavior, untested; external numbers marked (mem) are from memory, not re-checked.

| # | Function (lines) | Behavior | Type | Impact | Status |
|---|---|---|---|---|---|
| 1 | gh, fail (27, 52-57) | GitHub error detail cut to 300 chars, tool error to 800; status headers (rate limit) not surfaced | A | Harder diagnosis | C |
| 2 | gh, ghJson (47-64) | No retry, timeout or backoff; bare JSON.parse | A | Transient failures reach the caller | C |
| 3 | ghJson (38-40, 61-64) | Sends JSON Accept header. GitHub contents API omits content for 1-100 MB files in that mode | E | Callers decoding content fail above 1 MB (bears on WP1 state reads) | I |
| 4 | cut, ok (23-32) | Tool text cut at 60,000 chars with a marker, no continuation; combined across repo_read files | A | Later files lost; line headers can overstate what was returned; one very long line cannot be paged | C |
| 5 | repo_read (269, 284) | 10 files; 400 lines when no range, with a note | A | Explicit, recoverable | C |
| 6 | rawFile, repo_read (66-68, 280) | Raw media type reads large files (to 100 MB); decoded as UTF-8 text | E | Large reads work; binary files come back corrupted | C / I |
| 7 | repo_commit edits (403-405) | File read as text then rewritten: BOM and non-UTF-8 bytes are not preserved | A | Silent data change | I |
| 8 | repo_commit (388, 396-408) | Mode is 100644 unless executable:true, for content, edits, base64 and rename | A | Silently drops the executable bit of existing files | C |
| 9 | repo_commit (386-410) | No duplicate-path check; each edit entry starts from the parent commit | A | Two entries for one path can lose one | I |
| 10 | repo_commit schema (344-355) | message 500, branch 200, path 300, 40 changes, 50 edits; no size cap on content or base64 | A | Big changes need several commits | C |
| 11 | repo_commit (399, 405, 408, 412) | Text goes inline in one tree request; only base64 uses separate blobs; no chunking or fallback | A+E | Large writes have no reliable fallback | C (request limit untested) |
| 12 | repo_commit (365-372) | Missing branch is created before edits are validated | A | A failed commit can leave a new branch | C |
| 13 | repo_commit (417-421) | force:false (safe); any ref update error reported as 'branch moved' | A | Misleading message; no auto retry | C |
| 14 | repo_commit (422), run_command (545) | onEvent awaited after the action inside the same try | A | If onEvent throws, a done action is reported failed | I |
| 15 | repo_tree (253-258) | GitHub truncated flag declared but never checked; limit default 400, max 2000, no offset | A+E | Incomplete listing can look complete | C |
| 16 | blobSha (375-382) | Recursive tree truncation not checked | A+E | Rename may wrongly say file not found | I |
| 17 | repo_search (319) | Files over 1,000,000 bytes or containing NUL skipped with no notice | A | False 'no match' | C |
| 18 | repoFiles (113-119) | Whole archive held in memory; error above 80,000,000 bytes; no fallback. Worker memory (128 MB, mem) may fail first | A+E | Large repos cannot be searched | C / I |
| 19 | repo_search (299-336) | pattern 500, context 5, results 300 max (flagged); lines cut to 220 chars (not flagged) | A | Partial lines | C |
| 20 | patchSummary, show, diff (175-187, 448, 480-487) | Patch budget 12,000 default, 50,000 max; later patches dropped; no pagination (GitHub 300-file cap, mem) | A+E | Partial diff can look complete | C / I |
| 21 | repo_git branches, log (441, 457, 473-476) | 100 branches, no pagination; log 50 max, first message line 120 chars | A+E | Silent omission | C |
| 22 | repo_git delete_branch (466-470) | Only the default branch is refused; no assertWritable | A | claude-state (project records) or dev could be deleted unless GitHub protects them | C (protection not checked) |
| 23 | findExecRun (192-193) | Searches only the newest 50 dispatch runs | A | An older job reports 'queued' | C |
| 24 | run_command schema (522-526) | command 8000, commit_message 300, timeout 60 min | A+E | Long scripts must be committed as files | C |
| 25 | pickLines (226-233) | Lines cut to 400 chars; max 400 lines, so head above 400 (and grep without tail) is silently capped though schema allows 2000 | A | Missing log output | C |
| 26 | command_result (582-584) | Full log fetch does not check response.ok | A | An error page could be shown as the log | C |
| 27 | command_result (597-600) | Runs without full.txt: release and tag deleted on read, output then subject to the 60,000 cut | A | Cut output cannot be fetched again from the release | C |
| 28 | command_result, jobLogs, actions (196-214, 554, 587, 609-612) | 4 images; 2 jobs; 30 error lines; 300 chars per line; 50 s wait; 30 runs; 400 log lines | A | Partial logs, mostly unflagged | C |

### Active-project state
No direct reference to projects/_active.json or project records. Only link: the onEvent callback (422, 545), wired outside this file. Its text carries no repository name, so another repo's commit is logged without saying which repo.

### Large-file answer
Reading: works through the raw media type, output capped and pageable by lines. Writing and searching: no reliable fallback (rows 11, 17, 18).

## WP2-B: cloudflare/worker.ts (2026-12-30)
Source: "cloudflare/worker.ts" on "dev", all 541 lines reportedly inspected on 2026-12-30.

Provenance: these findings were recovered from the project conversation and supplied by the owner on 2026-12-31. The source audit was not independently repeated. "Confirmed" below means confirmed by that reported inspection. Nothing here verifies uninspected files or external transport behavior.

The following 14 findings were reported:

| # | Function / lines | Reported behavior | Type | Status |
|---|---|---|---|---|
| 1 | "githubRequest" (94–116) | Error details cut to 220 characters; no retry or timeout; unguarded JSON.parse | Artificial implementation choice | Confirmed by reported inspection |
| 2 | "errorResult" (74–77) | Errors cut to 500 characters without a truncation flag | Artificial implementation choice | Confirmed by reported inspection |
| 3 | "make_video" (64, 229–231) | Specs above 32,000 bytes rejected | Artificial implementation choice | Confirmed by reported inspection |
| 4 | "render_html" (248–255) | "html_path" 300, "ref" 200, edits 50; no HTML size cap in this section. A 500 KB cap is mentioned in a description, but "htmlspec.ts" was not inspected | Artificial implementation choice | Individual code restrictions reported; actual HTML cap unverified |
| 5 | "dispatchHtmlRender" (143–153) | Sharded dispatch failure falls back silently with console-only logging; possible double dispatch | Artificial implementation choice | Behavior confirmed; double-dispatch consequence inferred |
| 6 | "STARTED_RENDERS" (118) | Duplicate-render guard stored only in memory | Implementation + platform behavior | Cross-instance duplicate risk inferred |
| 7 | "findRunIn" (155–163) | Only newest 100 runs searched | Artificial implementation choice | Confirmed by reported inspection |
| 8 | "check_render", "wait_render" (398, 419, 462) | Reports cut to 2,000 / 800 / 400 characters without truncation flags | Artificial implementation choice | Confirmed by reported inspection |
| 9 | "readAsset", "check_render" (198–213, 396–397) | Assets loaded entirely into memory without a size check | Implementation + platform behavior | Code behavior reported; actual large-asset failure inferred |
| 10 | "list_toolbox" (304–309) | Five skills per call, with omissions listed | Artificial implementation choice | Confirmed by reported inspection |
| 11 | "make_image", "get_html_prompt" (315, 330–331) | Prompt 1,500, steps 8, topic 4,000, language 40 | Artificial implementation choice | Confirmed by reported inspection |
| 12 | "fetch" (495–539) | No independent request-body limit; relies on SDK and Cloudflare | External dependency | Own limit absent in inspected section; effective transport limit unverified |
| 13 | "fetch" (520, 537) | API key accepted in URL; raw error message returned on 500 | Implementation choice | Code behavior reported; possible secret exposure in logs inferred |
| 14 | "autoLog" wiring (282, 478–489) | No project or repository identity passed into logging | Artificial architecture defect | Confirmed by reported inspection |

### Correction to WP2-A (bears on WP2-A row 14)
The previous audit reported that "autoLog" catches its own errors ("project-tools.ts" 139).

Therefore:

- A logging failure does not necessarily cause the original write operation to fail.
- However, the failed activity log can be silently lost.
- The confirmed cross-project logging incident remains an OPEN defect.

A repository search on 2026-12-31 showed the matching try/catch in cloudflare/project-tools.ts (lines 135-139). The WP2-A table above is left as originally written.

### Active-pointer users
The reported search in "cloudflare/" identified active-pointer functions in "project-tools.ts":

- "resolveSlug"
- "setActive"
- "removeProject"
- "autoLog"

The write-tool callers reported include the relevant repository, account, development, and onboarding tools. Caller details already recorded in WP1 and WP2-A stand unchanged.

### Unresolved
The previous audit did not reproduce or trace the approximately 22,000-character checkpoint failure. No conclusion is drawn about its root cause.

## Incident: cross-project logging (OPEN)
autoLog writes to whichever project projects/_active.json names, not the project the work belongs to (WP1 item 6).

Two master-ecosystem commits are logged in claude-state:projects/cover-stock-update.json. Lines as read on 2026-12-31:

    12-30T17:51 auto: commit 68df696 to dev: docs(master-ecosystem): WP2-A audit of cloudflare/repo-tools.ts; next WP2-B
    12-30T17:51 auto: commit 05671ed to claude-state: checkpoint(master-ecosystem): WP2-A saved, next WP2-B

The original lines must not be edited or removed. That log keeps only the last 40 entries, so later activity will eventually drop them; this copy preserves them.

## WP2-C: identity, credentials, permissions, destructive operations (2026-12-31)
Read in full on dev (5ceb35e): cloudflare/account-tools.ts (273 lines), onboard-tool.ts (98), dev-tools.ts (168), gateway-tools.ts (25), upstreams.ts (11), src/gateway.ts (113), src/guard.ts (18), src/onboard-lib.ts (101), registry/repos.json (32).
Status: Confirmed = read in code (Observed = also seen running); Inferred = follows from code plus platform behavior, untested. Kind: Bug, Design, External. Severity: H/M/L. No failure below was deliberately reproduced.

| ID | File:lines | Finding and impact | Kind | Sev | Status |
|---|---|---|---|---|---|
| C1 | account-tools.ts 65-71, 99-101 | Any caller of the server can select any GH_TOKEN_* account on the gh_* tools; no per-project or per-repo restriction | Design | H | Confirmed |
| C2 | account-tools.ts 82-87; guard.ts 7-11 | Only the default branch of the engine repo is locked. claude-state (all project records and the pointer) is writable by ordinary commit tools. Observed: repo_commit 0c946ce edited a state file | Design | H | Confirmed, Observed |
| C3 | account-tools.ts 197-231 | gh_commit allows delete:true and whole-file replacement, and writes other repos' default branches, with no server-side owner approval (BRIEF requires it) | Design | H | Confirmed |
| C4 | dev-tools.ts 125-155 | ship accepts require_ci:false and any base branch; owner approval exists only as description text | Design | H | Confirmed |
| C5 | onboard-tool.ts 71-77 | exec_on_main, a flag set by the caller, is the only gate for writing another repo's default branch | Design | M | Confirmed |
| C6 | account-tools.ts 251-269 | gh_run_workflow dispatches any workflow, ref and inputs on any owned repo, with no allowlist | Design | M | Confirmed |
| C7 | account-tools.ts 228, 268; dev-tools.ts 163 | Log text omits the account for gh_commit and gh_run_workflow, and omits the repo for ship, so entries cannot be attributed reliably (adds to WP2-B 14) | Bug | M | Confirmed |
| C8 | account-tools.ts 197-227 | gh_commit takes full content but no expected base commit; a change made after the caller read the file is overwritten | Design | M | Confirmed; loss Inferred |
| C9 | onboard-tool.ts 84-87 | Any error reading context/<repo>.md counts as absent, so a transient failure can overwrite an existing note with the skeleton | Bug | M | Confirmed; trigger Inferred |
| C10 | onboard-tool.ts 81-89, 21-29 | Registry text is read before the commit parent is chosen; a commit in between can be lost | Bug | L | Inferred |
| C11 | onboard-tool.ts 51-93 | Onboarding is several separate writes, not atomic; on failure earlier writes remain and no log entry is made (log call is last) | Bug | M | Confirmed |
| C12 | dev-tools.ts 39-49, 80-90 | check jobs are never logged; an error while polling propagates without returning the job_id | Bug | M | Confirmed |
| C13 | dev-tools.ts 51-63 | Exec result release and tag are deleted on read; any read error is reported as 'no output published' | Bug | M | Confirmed |
| C14 | dev-tools.ts 141-142 | ship reads only 50 check runs; a failing run beyond them would be missed | Design | L | Inferred |
| C15 | registry/repos.json 3, 12-30 | A second global 'active' pointer (active repo); entries carry no account; 17 repos listed while gh_repos showed 20 (cartoon-assets, ninja-runner, video-engine absent) and 'unclassified' is empty | Design | M | Confirmed, Observed |
| C16 | gateway.ts 9, 20-22, 94, 102 | Upstream replies cut to 6,000 chars with a marker and no continuation; only the first tools/list page is read (noted to caller) | Design | L | Confirmed |
| C17 | account-tools.ts 111-118, 157-161 | gh_repos stops at 1,000 repos without a flag; gh_tree ignores GitHub's truncated flag | Design | L | Confirmed |
| C18 | account-tools.ts 13-31; gateway.ts 57-62 | GitHub calls have no retry or timeout (errors cut to 300 chars); the gateway has a 30 s timeout and no retry | Design | L | Confirmed |
| C19 | account-tools.ts 219-221; onboard-tool.ts 26 | Files are written with mode 100644, dropping an executable bit (same behavior as WP2-A row 8, other tools) | Bug | L | Confirmed |

Safeguards seen: no repo delete tool; ref updates are not forced; gateway takes allowlisted names only, refuses redirects and scrubs its key.

## WP2-D: workflows, job execution, wrangler.jsonc (2026-12-31)
Read in full on dev (b4cb13f): the 13 files in .github/workflows/, .github/actions/setup-render/action.yml, wrangler.jsonc. Read-only live check: run_command job aaea780072c547f99e8a8d3cb0bf3ba9 (repo visibility, branch protection, release prefixes, delete calls, test list). No failure was reproduced. Scripts called by the workflows were not read. Status, kind and severity as in WP2-C. Paths below omit .github/workflows/.

| ID | File:lines | Finding and impact | Kind | Sev | Status |
|---|---|---|---|---|---|
| D1 | repo setting; claude-exec.yml 130-133; render-html-sharded.yml 327-330; edit-media.yml 5-6 | The repo is public. claude-state (profile, project records, user data), command output releases and 158 docuvideo releases are readable by anyone, including notes that concern other repos | Design | H | Confirmed (private=false) |
| D2 | branch settings | No branch is protected, including main, dev and claude-state. New evidence for WP2-A row 22 and C2: GitHub adds no protection behind the code checks | Design | H | Confirmed |
| D3 | claude-exec.yml 33-34, 66-72 | The command runs with GH_TOKEN (contents: write), so it can push main or claude-state and delete releases. The main lock (line 89) covers only the commit step; persist-credentials:false (line 51) does not remove the env token | Design | H | Confirmed; push not attempted |
| D4 | claude-exec.yml 74-83 | The commit step ignores the exit code: a failed or timed-out command still commits and pushes its partial changes | Bug | H | Confirmed by code |
| D5 | claude-exec.yml 73-80 | The exit code is only written into the notes, so the run shows success when the command failed | Design | M | Confirmed by code |
| D6 | claude-exec.yml 92-99; no concurrency group except pages.yml 20-22 | Two jobs on one ref can race; the later push is rejected, not retried, and its changes are lost with the runner | Bug | M | Confirmed code; loss Inferred |
| D7 | claude-exec.yml 118-124 | Notes keep 60+200 lines (marked), 400 chars per line and 60,000 bytes (unmarked); full log cut at 5,000,000 bytes, unmarked | Design | L | Confirmed |
| D8 | claude-exec.yml 53-58 | setup node with cache:npm likely fails on a repo without a lock file, so the command never runs | Bug | M | Inferred |
| D9 | claude-exec.yml 40, 77 | Job limit 65 min includes setup; a 60 min command with over 5 min of setup would be killed by the job limit | Design | L | Inferred |
| D10 | kaggle.yml 69-74; analyze-media.yml 103-109; screenshot.yml 100-105 | Old-release cleanup has no error guard under set -euo pipefail and runs before publishing: one failed delete (e.g. two jobs at once) loses the new result. claude-exec.yml 126 has the guard | Bug | M | Confirmed code; trigger Inferred |
| D11 | render-video.yml 16-17, 35-36, 60-84 | One job has contents: write, keeps checkout credentials, runs npm install scripts and renders the caller's spec. render-html.yml separates render from publish | Design | M | Confirmed |
| D12 | edit-media.yml 27-31, 52-54, 86-89, 103-110 | Scripts come from any ref given by the caller and run with a contents: write token | Design | M | Confirmed |
| D13 | render-html-sharded.yml 95-98, 108-113, 235-238 | fail-fast stops all shards on one failure; no automatic retry; voice shards restore the cache but never save it themselves | Design | M | Confirmed code; lost work Inferred |
| D14 | workflows render-html*.yml, render-video.yml; delete search in cloudflare, src, scripts | No code found that deletes docuvideo- releases; 158 exist, growth is unbounded | Design | M | Confirmed (search only) |
| D15 | ci.yml 4-9, 41-45 | CI runs only on dev pushes and PRs to main. The Python test list is hand-written; 11 scripts/test_*.py are not in it (capcut, chunk_plan, ear_levels, ear_onsets, flatness_live, fx_model, sound_timing, speakers_live, stage3d, toolbox_libs, visual_inputs); whether they need ffmpeg or a browser was not checked | Design | M | Confirmed |
| D16 | media-draft-test.yml 7-10, 148-169 | A test job ends with exit 1 on purpose and runs on a dev push that changes the file, leaving a red check that would block ship | Bug | L | Confirmed code |
| D17 | render-html-sharded.yml 42-56, setup-render/action.yml 49-70 | A missing or unreadable image falls back to unpinned installs with only a notice, so results can differ between paths | Design | L | Confirmed code; difference Inferred |
| D18 | wrangler.jsonc 3-15 | One Worker, repo and branch are fixed in vars; there is no staging environment | Design | M | Confirmed |

Safeguards seen: job_id is format-checked before use in publish steps; render-html, screenshot and analyze run with read tokens and publish in a separate job; main is refused by the exec commit step.

## Owner decision on D1 (2026-12-31)
The repository stays PUBLIC. Do not propose making it private. Never store secrets, tokens, passwords, private keys or sensitive personal data in public GitHub files. D1 above remains as evidence of what is publicly readable.

## WP2-E1 module 1: cloudflare/release-tool.ts (2026-12-31)
Read on dev (e6b7958): release-tool.ts (all 43 lines), src/release-view.ts, src/__tests__/release-view.test.ts, repo-tools.ts 1-75, worker.ts 90-118 and 195-215. Nothing executed. Tests cover the formatter only, not the tool handler.

| ID | File:lines | Finding, evidence and impact | Limit | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E1-R1 | release-tool.ts 15-24, 35 | No repo argument; every request uses the engine env, so releases of other repos cannot be viewed with this tool | Ours | M | Confirmed | Accept a validated repo (repoEnv) and show it in the output |
| E1-R2 | release-tool.ts 18, 32, 39 | List returns 20 by default, 50 at most, with no offset or cursor and no sign that more exist; older releases cannot be listed (158 docuvideo releases seen in WP2-D) | Ours | M | Confirmed | Page or cursor, plus total or 'more' flag |
| E1-R3 | release-tool.ts 34-39 | A prefix search stops after 5 pages (500 releases) without saying so; 'no releases match' could then be false | Ours (page size 100 is GitHub's) | L | Confirmed code; trigger Inferred | Say how far it searched; allow continuing |
| E1-R4 | release-tool.ts 11, 30 | Text files are cut at 12,000 chars. The cut is marked, but there is no offset, so the rest of a report or log cannot be read through this tool | Ours | M | Confirmed | offset/length arguments |
| E1-R5 | release-tool.ts 25, 39; release-view.ts 12 | body=true cuts release notes at 600 chars with no marker (release-view.test.ts 17-21 asserts the unmarked cut) | Ours | L | Confirmed | Add a cut marker and a way to read the full body |

Related, not counted again: line 29 downloads the whole asset before cutting it although asset.size is known at line 27 (same root as WP2-B 9).
Safeguards seen: read-only calls; text extensions only; the token is not forwarded on the download redirect (worker.ts 208-210).

## WP2-E1 module 2: cloudflare/kaggle-tool.ts (2026-12-31)
Read on dev (57023be): kaggle-tool.ts (all 51 lines), .github/workflows/kaggle.yml, scripts/kaggle_job.py (all 83 lines), src/video-repo.ts, wrangler.jsonc, worker.ts 215-217 and 478-490. No test file for this tool or script was found by text search. Nothing executed; no Kaggle call made. kt = cloudflare/kaggle-tool.ts, kj = scripts/kaggle_job.py, ky = kaggle.yml.

Targeting note (also bears on E1-R1): kaggle, analyze and gh_releases use VIDEO_REPO, not GH_REPO (worker.ts 217). Both are control-center today. If they ever differ, gh_releases would no longer see exec- releases, which run_command creates in the control repo (Inferred).

| ID | File:lines | Finding, evidence and impact | Limit | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E1-K1 | kt 27-38; worker.ts 483 | No log entry is made for a started job (no callback wired). The job_id comes back only after up to 85 s of polling; if that reply is lost, it must be found by hand in the workflow run names | Ours | M | Confirmed code; loss Inferred | Record job_id at dispatch, with repo and project |
| E1-K2 | kt 36 | Every error from the release lookup (auth, rate limit, server) is swallowed and ends as status 'running' | Ours | M | Confirmed | Treat only 404 as pending; report other errors |
| E1-K3 | kt 24-38; ky 37, 62-74 | The workflow run state is never checked. A failed publish, a cancelled or timed-out run, or a valid-looking but unknown job_id all answer 'running' indefinitely | Ours | M | Confirmed code; not reproduced live | Look up the run and report failed or missing |
| E1-K4 | kt 40-45 | A result without files is deleted on the first read (delete errors ignored). If that reply is lost, later calls say 'running' and the report is gone. For run, the slug can still be rebuilt as dv- + first 12 of job_id (kj 39). Same pattern as C13 | Ours | M | Confirmed | Keep reports for a fixed retention time |
| E1-K5 | kj 14, 58-65 | Only files among the first 20 by sorted path and within a running 200 MB total are published; logs and skipped files still count toward both. Nothing says which files were left out | Ours (not a GitHub release limit) | M | Confirmed | Publish a manifest; split or continue large sets |
| E1-K6 | kj 65 | Files are copied by name only, so equal names in different folders overwrite each other with no notice | Ours | M | Confirmed code; not reproduced | Keep relative paths in names or archive the tree |
| E1-K7 | kj 19, 57, 66 | The result of 'kernels output' is ignored: a failed download can report ok=True with missing files. A 600 s command timeout drops the run into ok=False with no files | Ours | M | Confirmed code; trigger Inferred | Check the download exit code and verify files |
| E1-K8 | kj 21, 62, 81; kt 45 | Output keeps 2,500 chars per command and per log tail, 20,000 per report, then only the first 6,000 are returned. No markers; the last part (often the error) is what gets lost. Full logs are not published | Ours | M | Confirmed | Mark cuts; attach full report and logs as files |
| E1-K9 | kt 14, 17; kj 36, 42-46 | Only one .py file from the repo, script kernel, internet always on, GPU fixed to T4; no datasets, notebooks, extra files or cancel action | Ours (quotas and hardware are Kaggle's) | M | Confirmed | Optional metadata, file list, accelerator and cancel |
| E1-K10 | kj 44, 62-65; ky 74 | The kernel is private, but its outputs and log tail are republished on a release of a public repository. The description says 'public output links'; there is no private option or secret check | Ours | M | Confirmed | Opt-in publishing; private artifact path |
| E1-K11 | ky 72 | Cleanup looks only at 100 listed releases. Old kaggle- releases outside that window would stay public; it also runs only when another Kaggle job runs | Ours | L | Confirmed code; trigger Inferred | Page through all releases; scheduled cleanup |

Related, not counted again: D10 (unguarded cleanup can lose the new result).
Safeguards seen: job_id format check (kt 24, ky 70); script path must stay inside the checkout (kj 35-37); the helper script comes from the dispatch ref, not the caller's ref (ky 39-46, 61).

## WP2-E1 module 3: cloudflare/analyze-tool.ts (2026-12-31)
Read on dev (905435c): analyze-tool.ts (all 103 lines), src/analyze-flow.ts, src/transcript.ts, src/compare.ts, src/analyze-timeline.ts, src/video-repo.ts, .github/workflows/analyze-media.yml, scripts/analyze_job.py, analyze_compare.py, transcribe_fallback.py, transcribe_check.py, analyze_media.py (lines 1-60 and searches), worker.ts 85-218, and the tests analyze-flow, analyze-compare, words-over-sounds (all three are in npm test). ear_report.py not read. Nothing executed. at = cloudflare/analyze-tool.ts, af = src/analyze-flow.ts, am = analyze-media.yml, aj = scripts/analyze_job.py, ac = scripts/analyze_compare.py, cm = src/compare.ts.

| ID | File:lines | Finding, evidence and impact | Limit | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E1-A1 | am 6-14, 63-64, 72-73, 76-81, 107-109; af 239 | The repo is public. Soundtrack chunks, frames and report go to a 1-day workflow artifact and to an analyze- release; an abandoned release stays until a later analyze run cleans it up. The payload (source url, ear transcript lines) is a step env value, which run logs print. A private or signed link can be exposed. The tool description gives no warning | Ours | H | Confirmed config; public log and artifact access Inferred | Private transfer path; mask url and lines; warn |
| E1-A2 | at 26-30, 82 | Every release lookup error (auth, rate limit, server) becomes 'no release', so the call answers 'running'. A run lookup error also means 'not failed' | Ours | M | Confirmed | Only 404 means pending; report other errors |
| E1-A3 | af 181, 185, 257-259; at 69-74 | Releases are deleted before the reply is delivered. If the reply is lost, a repeat with the same id finds nothing and a successful run is not 'failed', so it answers 'running' and the report is gone (same pattern as C13, E1-K4) | Ours | M | Confirmed code; not reproduced | Keep results for a retention time |
| E1-A4 | af 156, 168-175, 198, 219, 239 | A passed id is not checked against job_id, url, script or before. A wrong id returns another file's report, and follow-up runs use the new source, which can mix two files in one report | Ours | M | Confirmed code; mixing Inferred | Store the request with the run and compare |
| E1-A5 | at 80-86; af 39-50 | Failure detection reads only the newest 30 runs. An older failed run, or an unknown id, answers 'running' indefinitely. The comment at at 81 says a failed run makes no release, but the publish job runs with if: always() | Ours | M | Confirmed code; not reproduced | Store run identity; report missing |
| E1-A6 | af 69-84, 193-204 | One failed Whisper call or chunk read (transient too) is saved as failed: no retry, the whole file moves to faster-whisper small.en and earlier Cloudflare words are dropped. The switch is stated in the output | Ours | M | Confirmed | Retry non-quota errors; resume per chunk |
| E1-A7 | at 78; cm 22, 28-36; transcribe_fallback.py 26, 32 | Speech check is English only, with no language argument. Script and heard words are stripped to a-z and 0-9, so Bangla text disappears; the script match can be meaningless (even 0/0 words, 0 faults) with no warning. Numbers above 99 are not read as words | Ours | H | Confirmed code; Bangla output Inferred | Language argument, Unicode tokens, refuse unsupported |
| E1-A8 | at 20; cm 79-87 | Script match builds a full script-words x heard-words matrix in the Worker. A 20,000 char script (the schema maximum) means millions of cells and may exceed Worker memory or CPU | Ours + platform | M | Inferred | Banded or chunked alignment |
| E1-A9 | af 92-99, 134, 143; aj 138; ac 86-99; af 176-182 | Transcript cut at 5,000 chars (marked) with no way to read the rest. Ear check covers only the first 60 lines, 200 chars each, with no notice. Compare lists 40 word differences, 30 picture spans, 10 findings; the full compare.json is deleted without being returned | Ours | M | Confirmed | Mark cuts; return or keep full files |
| E1-A10 | at 13, 18-22; aj 45-46 | No repo argument: job_id reads only releases of the video repo; other repos' renders need a public url (no auth is sent for urls, aj 62) | Ours | M | Confirmed | Validated repo argument, shown in output |
| E1-A11 | at 56-68 | A file is replaced by delete then upload, so a failed upload loses cf.json or a started marker (rework or double run). If the release lookup failed, known.get(id)! is undefined and the error is unclear | Ours | L | Confirmed code; trigger Inferred | Upload new name first; check the release |
| E1-A12 | at 32, 75-76 | A test switch is live in production: a url ending #nocf turns Cloudflare transcription off | Ours | L | Confirmed | Move behind a test-only setting |
| E1-A13 | src/__tests__ | Tests use a fake AnalyzeIO. The real adapter in analyze-tool.ts (lookup errors, retries, write, failure) has no test (search found only worker.ts importing it) | Ours | L | Confirmed (search) | Test with a mocked fetch |

Related, not counted again: D10 (unguarded cleanup, am 107), WP2-B 9 (assets loaded into memory), WP2-A row 1 (error cut to 800), E1-K1 (no log entry for a started job; same at worker.ts 484), the VIDEO_REPO targeting note above.
Safeguards seen: job_id, id and https checks (af 153-164, aj 43, 60-62, am 104); size, time and duration limits fail with a message (aj 22, 62; ac 65-66; analyze_media.py 522); read token for analysis, write token only in publish; upload state checked and read retried (at 43-55); doubtful words marked UNSURE.

## WP2-E2 module 1: cloudflare/edit-tool.ts (2026-12-31)
Read on dev (88fdc77): edit-tool.ts (all 130 lines), src/edit-flow.ts, src/__tests__/edit-flow.test.ts, .github/workflows/edit-media.yml, scripts/edit_job.py, scripts/media_fetch.py, skills/video/video-editing.md, worker.ts 88-215 and 470-494, repo-tools.ts 20-72; edit-media-test.yml (lines 1-40 and searches). edit_run.py and the other media scripts were not read. The tool was not executed. Read-only checks: step env lines in Actions logs, run names, release counts. et = cloudflare/edit-tool.ts, ef = src/edit-flow.ts, ey = .github/workflows/edit-media.yml, ej = scripts/edit_job.py, mf = scripts/media_fetch.py.

| ID | File:lines | Finding, evidence and impact | Limit | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E2-ED1 | ey 103-110; et 57, 68 | The payload is a step env value, so the runner log prints it, and the repo is public. It can carry a Drive file id (import), plan and subtitle text (render) and overlay html. A file shared by link could be fetched by anyone who reads the id. This contradicts ey 5 and video-editing.md 6 and 15 | Ours (printing step env is GitHub behavior) | H | Confirmed; Observed in run logs | Pass private data through the draft, or read it from the event file without env; then decide on old logs with the owner |
| E2-ED2 | et 13, 106; ef 86-89 | Each text result is cut at 8,000 chars with no marker and no offset. A long transcript.txt or lines.json is silently partial, and lines.json is then not valid JSON. transcript.json and probe.json are neither shown nor listed | Ours | H | Confirmed | Mark cuts; offset/length or a file argument; list every stored file |
| E2-ED3 | et 14-15, 101-104; ef 90-91 | Only 6 images are returned and any above 800,000 bytes is dropped. Skipped images are not mentioned anywhere | Ours (MCP client limits not verified) | M | Confirmed | List skipped images; allow fetching by name |
| E2-ED4 | et 21-32, 41-43; mf 41-48 | Release search stops after 5 pages (newest 500). Older drafts and public share copies then read as absent: 'No media drafts' or 'No media release (deleted or wrong id)'. The runner pages through all, so the two disagree. About 180 releases today; docuvideo- releases only grow (D14) | Ours (page size 100 is GitHub's) | M | Confirmed code; trigger Inferred | Page to the end or look up by tag; say when a search was partial |
| E2-ED5 | et 72-96 | A result older than the newest 10 edit-media runs, an unknown id, or a wrong but well-formed media_id answers 'queued, call again' with no end | Ours | M | Confirmed code; not reproduced | Store run identity at dispatch; report not found |
| E2-ED6 | et 82-90 | Every run lookup error (auth, rate limit, server) is swallowed and replaces the last known run with nothing, so the answer is 'queued' (same pattern as E1-K2 and E1-A2) | Ours | M | Confirmed | Report non-404 errors |
| E2-ED7 | ej 285-295, 54-69; mf 66-67; et 95 | If an import fails before the draft exists (bad link, no picture, rejected name), the status cannot be stored. The real reason is never printed or saved; the user only sees 'ended without storing results' | Ours | M | Confirmed code; not reproduced | Create the draft first, or return a sanitized error code through the run |
| E2-ED8 | ej 290-293; mf 31-38, 75-85, 132-136 | Results upload one by one with no retry, status last. One failed upload (or a file of 2 GiB or more) means no status: the tool shows nothing, although earlier files may be in the draft, and the rest is lost with the runner | Ours (2 GiB per asset is GitHub's) | M | Confirmed code; trigger Inferred | Retry uploads; always store a status listing what succeeded |
| E2-ED9 | et 36, 112-124 | One call deletes a draft with every original and result. No confirm argument, no check for a running job, and the description does not ask for owner approval | Ours | M | Confirmed | Require confirm; list what will be lost; refuse while a job runs |
| E2-ED10 | et 114-119, 42 | Share delete removes the release, then the tag ref: if the second call fails, the call errors and a retry finds no release. A leftover draft share- release would be listed as PUBLIC, and lookup by tag does not return drafts (GitHub, from memory) | Ours + external | L | Inferred | Make delete idempotent; find shares through the list; show draft state |
| E2-ED11 | mf 169-175; media-draft-test.yml 142 | No retention: nothing schedules prune and the tool cannot call it. Media drafts and public share- copies stay until removed by hand (7 drafts and 3 share releases counted) | Ours | M | Confirmed (search); Observed counts | Scheduled prune with a stated retention; expiry for public copies |
| E2-ED12 | mf 123-126; ej 19, 121-124, 201-208; video-editing.md 20 | The documented 'words' step takes transcript result-<job>-transcript.json, but the download skips every result- file, so the step cannot find it. No test found for this path | Ours | M | Confirmed code; not executed | Download the named transcript for this step; add a test |
| E2-ED13 | et 37; ef 8, 65; ej 156-157, 230-231 | payload is capped at 60,000 chars with no file or chunk path; also 12 pre steps and 20,000 chars of overlay html. The platform cap for all dispatch inputs together is 65,535 chars. Large non-Latin payloads may also hit the Linux per-variable env size (from memory) | Ours 60,000; GitHub 65,535 | M | Confirmed; env case Inferred | Store the plan as a draft asset and pass its name |
| E2-ED14 | et 21-28, 80-92, 101-106 | Each poll repeats the release pages plus a run lookup, and results add two requests per file. With more releases, one call can pass the Workers Free cap of 50 external subrequests. The account's plan was not checked | External limit, our design | M | Inferred | Fetch by tag or id; fewer polls; cache the release |

Smaller note, not counted: the import name rule (ef 12, up to 64 chars, may start with 'result-') is wider than the runner's (ej 116, 60 chars); a name starting 'result-' is then skipped on download (mf 125).
Related, not counted again: E1-K1 (no log entry for a started job; worker.ts 486), D6 (no concurrency group), E1-R1 (no repo argument; VIDEO_REPO only).
Safeguards seen: id and media_id formats checked (ef 2-6, 59-64); only https Drive links accepted (ef 15-23); published media releases are not deleted by the tool (et 121); share needs a named rendered mp4 (ef 73-76); a half-made share is removed (mf 101-106); file names are checked in the runner (ej 114-118). Untested: edit-flow.test.ts covers the pure helpers only; no test of the tool handler was found (only worker.ts imports it).

## WP2-E2 module 2: cloudflare/shot-tool.ts (2026-12-31)
Read on dev (b06001d): shot-tool.ts (all 62 lines), .github/workflows/screenshot.yml, scripts/screenshot.py, scripts/shot_voice.py, scripts/page_ready.py, scripts/test_shot_voice.py, scripts/visual_qa_baseline.py, .github/actions/setup-render/action.yml, ci.yml 36-46, render_html.py 705-737 and 841-862, repo-tools.ts 1-80, worker.ts 85-218 and 468-495. Nothing executed; no screenshot run or run log was inspected. st = cloudflare/shot-tool.ts, sy = .github/workflows/screenshot.yml, sp = scripts/screenshot.py, sv = scripts/shot_voice.py, rh = scripts/render_html.py.

| ID | File:lines | Finding, evidence and impact | Limit | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E2-SH1 | sy 66-72, 105; st 12-24, 34 | The repo is public. The payload (url, path) is a step env value that run logs print; the page picture and report are published on a release; a failure also prints the log, which can name the url. A private or signed link, or private page content, can be exposed. The workflow input says 'No secrets' but the tool description does not | Ours (printing step env is GitHub behavior) | H | Confirmed config; public log and release access Inferred (step env printing was Observed for edit-media, E2-ED1) | Warn in the description; private transfer path; keep the url out of env and logs |
| E2-SH2 | st 28-29, 38-44 | The workflow run is never checked. An unknown, already collected or cleaned-up job_id, a run that never started or a failed publish step all answer 'running' with no end | Ours | M | Confirmed code; not reproduced | Look up the run; report failed or not found |
| E2-SH3 | st 42 | Every release lookup error (auth, rate limit, server) is swallowed and ends as 'running' | Ours | M | Confirmed | Only 404 means pending; report other errors |
| E2-SH4 | st 45-49 | Release and tag are deleted before the reply is delivered. If the reply is lost, the picture and report are gone and a repeat answers 'running'. Delete errors are ignored | Ours | M | Confirmed code; not reproduced | Keep results for a retention time |
| E2-SH5 | sp 92-95; st 49-50; sy 72 | Report cuts have no marker or count: title 120 chars, first 20 problems, 300 chars each, then 3,000 chars in the tool. A later page error or a READY failure can be dropped behind early warnings. On failure the 800-char error keeps the start of the log tail, so the final error line can be lost (the 800 limit is WP2-A row 1) | Ours | M | Confirmed code; not reproduced | Mark cuts and counts; put errors before warnings; keep the end of a failure log |
| E2-SH6 | sp 41, 59, 62-71; rh 845-849 | The screenshot serves a page at its repo path; the render serves it at the root. In a page inside a subfolder, relative lib/ tags resolve to the subfolder and are not served (visual_qa_baseline.py 22 works around this) | Ours | M | Confirmed code; not reproduced | Serve video pages at the root, as the render does |
| E2-SH7 | sp 62-73; rh 843-853 | The screenshot allows all network requests and repo files; the render aborts everything except the page, lib/ and allowed assets/. A CDN font or script looks right in the screenshot and is missing in the render; render spec assets are absent in the screenshot | Ours | M | Confirmed code; difference not reproduced | Render-parity mode that blocks the same requests and reports them |
| E2-SH8 | sv 32-34; sp 54-73; rh 726-732 | lib/ files and the toolbox are served only to pages detected by the text 'DURATION' and 'seek'. Other repo pages using lib/ get nothing. A video page that sets window.VOICE itself gets no toolbox or GSAP, although the render injects both | Ours | M | Confirmed code; not reproduced | Serve libs to every repo page; make only the voice stub conditional |
| E2-SH9 | sp 83-84; st 22 | time: a page without window.seek ignores it silently; a seek that throws ends the script, so no picture is taken at all | Ours | M | Confirmed code; not reproduced | Report a missing seek; catch the error and still take the picture |
| E2-SH10 | sp 78-82 | window.READY is awaited only for path, not url, so a url page that loads late assets can be captured early. The description does not say so | Ours | L | Confirmed code; early capture Inferred | Await READY for any page that defines it |
| E2-SH11 | sp 16, 88-92 | full_page is cut at 6,000 px high and at the viewport width. The report still says full_page=True, and there is no offset to get the rest | Ours | M | Confirmed | Report the cut; offset or several images |
| E2-SH12 | sp 45-48; st 18-21 | width, height and wait_ms are clamped silently (200-2160, 200-3840, 0-30000 ms) and the schema states no range. The clamped size appears in the report; wait_ms does not. The 1280x720 default crops 1920 or 9:16 video pages unless size is passed | Ours | L | Confirmed; crop Inferred | State ranges; report applied values |
| E2-SH13 | sy 103; st 47-48 | A result never collected stays public until a later screenshot run, and cleanup sees only 100 listed releases, so older shot- releases outside that window stay (same pattern as E1-K11) | Ours | L | Confirmed code; trigger Inferred | Page through all releases; scheduled cleanup |
| E2-SH14 | sy 57-61, 102; st 34 | A bad ref or setup failure yields only 'failed before the page was opened', with no reason, run id or link. The ref is checked out for url requests too, so a bad ref fails them | Ours | L | Confirmed code; not reproduced | Return run link and failed step; skip checkout for url |
| E2-SH15 | st 10, 15-17; worker.ts 217, 487 | No repo argument: path reads only the video repo; HTML in other repos needs a public url | Ours | L | Confirmed | Validated repo argument, shown in output |
| E2-SH16 | scripts/test_shot_voice.py; ci.yml 43 | Only the shot_voice helpers are tested. No test of the tool handler or screenshot.py was found | Ours | L | Confirmed (search) | Mocked handler test; a browser test of screenshot.py |

Related, not counted again: D10 (unguarded cleanup can lose the new result, sy 103), E1-K1 (no log entry and job_id only after polling; worker.ts 487), WP2-B 9 (asset loaded into memory), WP2-A row 1.
Safeguards seen: job_id format check (st 28, sy 101); path must be a file inside the checkout (sp 37-40); http(s) only (sp 42-43); the page runs with a read token and only publish can write (sy 21-23, 88-89); checkout credentials not persisted (sy 56, 61); scripts come from the dispatch ref, not the caller's ref; a READY failure still takes the picture (sp 79-82).

## WP2-E2 module 3: cloudflare/asset-tool.ts (2026-12-31)
Read on dev (7f61074): asset-tool.ts (all 91 lines), repo-tools.ts 1-40 (ok, fail, cut), worker.ts 470-541, project-tools.ts (search hits), scripts/render_html.py 58-95 and 979-986 (search), scripts/asset_manifest.py, test_asset_manifest.py (lines 1-30), fx-surface.js 1-12, src/__tests__/budget.test.ts, package.json, wrangler.jsonc, cloudflare/tsconfig.json, ci.yml, skills.ts (parts), file-skills.ts (search hits), GAPS.md 78-84, CAPABILITIES.md (parts), PROFILE.md (search hit). The last commit touching asset-tool.ts is 5949509 on both main and dev. as = cloudflare/asset-tool.ts, rh = scripts/render_html.py.

Runtime checks (live connector, read-only find_asset calls, limit 3; deployed Worker version itself not verified): photo 'mountain lake', 'moon surface Apollo', 'cat', 'Wright brothers flight' each returned 'No photos found.'; icon 'home' returned 3 Apache-2.0 results; texture 'wood' returned 3 Poly Haven results. No workflow was run and no log was read.

| ID | File:lines | Finding, evidence and impact | Scope | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E2-AS1 | as 23-30, 49-56 | Live photo search returned nothing for 4 of 4 queries, including common subjects, while icon and texture calls worked. Cause not verified: the reply does not say which provider answered. CAPABILITIES.md 215 (measured 2026-12-13, from a runner) recorded an Openverse 403 challenge; Worker behavior was not inspected. Commit 5949509 was meant to fix an empty 'Wright brothers flight...' search | Mixed (cause unverified) | H | Runtime-observed (symptom) | Report provider and HTTP status; then diagnose from the Worker |
| E2-AS2 | as 23, 30, 49-55 | Every Openverse error (403, 429, bad request, bad JSON, network) switches to Commons with no notice, and the Openverse reason is lost. An empty Openverse answer does not try Commons. A provider error sent with HTTP 200 and no results would read as 'No photos found.' | Ours | M | Confirmed code; HTTP 200 error case Inferred | Name the source; keep both errors; separate failure from zero results |
| E2-AS3 | as 21-30 | Commons: only the first 30 matches are fetched and the licence filter runs afterwards, with no continuation. 'No photos found.' can be false | Ours | M | Confirmed code; not shown to cause AS1 | Follow the API continuation until enough files qualify, or say how far it searched |
| E2-AS4 | as 28, 35, 38, 50, 54, 69, 81 | No offset, total or 'more' flag for any source; limit is silently clamped to 1-20 (default 8) and the schema states no range. Photo titles are cut at 60 characters with no marker (against the BRIEF rules on limits and truncation) | Ours (Openverse anonymous page size is 20) | M | Confirmed | Paging argument, stated range, marked or full titles |
| E2-AS5 | as 17-28, 47, 54 | Provenance is dropped: no creator, source page or licence link. A cut Commons title may not identify the file again. The Commons filter trusts the uploader-entered short licence name, accepts country-specific PD- labels and requests no restriction fields | Mixed | M | Confirmed | Return source page URL, author, licence URL and restrictions |
| E2-AS6 | as 37-43, 77; scripts/asset_manifest.py 15 | Icons from every licence set are returned, unfiltered and without saying whether credit or share-alike applies; skills ask for CC0 (genres-info.md 6). Some licence strings (for example CC0-1.0, OFL-1.1) are not in the manifest's free list and would be rejected | Ours | M | Confirmed code; rejected strings Inferred (not observed) | Licence filter or flag; map SPDX ids to the manifest list |
| E2-AS7 | as 8-12, 39-42, 54 | No timeout, retry, Retry-After or cache. Only 429 gets a hint. A non-JSON 200 or a changed response shape ends as a bare parse or TypeError message. Openverse anonymous limits (20 a minute, 200 a day, third-party report) may be shared with other users of Cloudflare addresses | Mixed | M | Confirmed code; limits Inferred | Timeout, one bounded retry, short cache, shape checks |
| E2-AS8 | rh 74-84, 983 | Downstream of the returned URLs: the download sends User-Agent 'docuvideo' with no contact, never retries, and one failure ends the render. Wikimedia asks for contact details and limits unidentified API clients harder (https://enterprise.wikimedia.com/wikimedia-api-rate-limits/; media host limit not verified). GAPS.md 81 records a render lost to HTTP 429 (job 1f69d370, source URL unknown). Files are not stored or hashed, so a URL can change or disappear | Mixed | M | Confirmed code; past 429 recorded by an earlier session, not re-run | Identifying User-Agent; retry 429 and 5xx; keep a copy and hash |
| E2-AS9 | as 71-72, 77 | The description says 'Returns URLs', but model, texture and hdri return a files-API JSON address, not a file, with no format or resolution. The texture URL pattern is written only in fx-surface.js 4-6 | Ours | L | Confirmed; output shape Runtime-observed (texture) | Resolve download URLs by format and size, or say a second step is needed |
| E2-AS10 | as 60-69 | The whole Poly Haven list for a type is downloaded and parsed on every call. This may exceed Worker CPU limits (plan not checked) | Mixed | L | Inferred (one texture call succeeded) | Cache the list or filter at the provider |
| E2-AS11 | as 61-69, 80 | A blank query passes validation. For Poly Haven the word list is then empty, everything matches, and popular assets are returned as if they were hits | Ours | L | Confirmed code; not executed | Trim and require at least one word |
| E2-AS12 | PROFILE.md 20; skills/video/best-video.md 13; project-tools.ts 19; skills.ts 291, 307 | Conflicting rules on using find_asset: the 12-28 owner rule says own visuals only (no stock pictures or icons), but server instructions, the built-in skill fallback and other skill files (director.md 18, genres-info.md, genres-explain.md 14, genres-promo.md 14) still tell agents to use it | Ours | L | Confirmed; rule owner-confirmed 2026-12-31 (see 'Owner decision on E2-AS12'); texts still conflict | Align all conflicting texts in a separately authorized documentation task |
| E2-AS13 | src/__tests__ | No test of findAssets, commonsPhotos or the handler was found; CI only typechecks and builds the module, so AS1 would not be caught | Ours | L | Confirmed (search) | Mocked-fetch tests for success, fallback, errors and licence filter; a manual live check |

Related, not counted again: WP2-A row 1 (error cut to 800, same fail helper), WP2-B 13 (the /mcp key in the URL guards this tool too). The 60,000-character cut (WP2-A row 4) is not a practical risk here (at most 20 lines).
Safeguards seen: fixed https hosts and URL-encoded query, so no caller-chosen host or path; query 1-100 characters and limit clamped; read-only GETs with no token or secret; no file, GitHub, release or job writes; no autoLog, so no effect on project logs or the active pointer; errors name the host and set isError; Poly Haven gets an identifying User-Agent and is credited in the output, which matches its current API terms (https://polyhaven.com/our-api); Commons requests identify the repository; the downloader enforces https including redirects and a size cap.
Checked, no finding: repository and project identity (the search is not repository-specific), GitHub API use, path traversal, uploads, publication, job ids, polling, duplicate requests, concurrency, cleanup and retention (none exist in this module).

## Owner decision on E2-AS12 (2026-12-31): owner-confirmed
The 2026-12-28 'Own visuals only' rule still stands. For ALL video generation:
- No stock pictures, stock icons or stock clips.
- No AI-generated pictures, icons or clips.
- Visuals are made by the engine with HTML, FX, SVG, CSS or 3D.
- The owner's own supplied clips are allowed.
- Do not call find_asset or make_image to obtain pictures for video scenes.

Boundary: this restricts video-generation workflows only. Do NOT remove or disable find_asset globally; it may stay available for non-video projects and other legitimate asset discovery. Conflicting skill and instruction texts are NOT changed yet; that needs a separately authorized documentation task.

## WP2-E2 module 4: cloudflare/video-memory-tool.ts (2026-12-31)
Read on dev (16d53e3): video-memory-tool.ts (all 41 lines), src/video-memory-lib.ts (all 91), src/__tests__/video-memory.test.ts (all 42), project-tools.ts 1-240 and 325-351 (readJson, writeJson, ensureBranch, autoLog, videoText, project_resume), repo-tools.ts 1-90, worker.ts (registration and key check, search hits), budget.test.ts (search hit), package.json (test entry), skills video_memory mentions (best-video.md 23, motion-styles.md, skills.ts 112, skill-digests.ts 64). vt = cloudflare/video-memory-tool.ts, vl = src/video-memory-lib.ts, pt = cloudflare/project-tools.ts.

Runtime checks: (a) a local probe of the pure functions, built from dev on a GitHub runner (run_command job 97a4ebf3077b455cafb13d529489ec02), no state written; (b) a read-only size and count check of claude-state:video/channel.json: 12,818 bytes, 5 videos, 130 used items, 26 style lines, none unfinished. The video_memory tool and the deployed Worker were not exercised. Note: (a) and (b) ran through run_command, which dispatches the claude-exec workflow and adds a project log line; the session brief had asked for no workflow triggers during testing.

| ID | File:lines | Finding, evidence and impact | Scope | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E2-VM1 | vl 4, 7, 11, 54-59, 61-62; pt 10; vt 8, 27-32 | One global state file with no project or channel key. Used items, style lines, the improve note and the single unfinished slot are shared by all work; setting a new channel name keeps the old channel's data. One unfinished video blocks every other start | Ours | M | Confirmed | Key state by channel/project; show which one is used |
| E2-VM2 | vl 71-86; vt 12-23, 26-36 | save, done and drop take no title or video id and act on whatever video is unfinished. Another session can overwrite next/job_id, finish or delete it. After a write conflict the action is re-applied to the newer state, which may hold a different video | Ours | M | Confirmed code; cross-session damage Inferred | Return a video id at start; require it for changes |
| E2-VM3 | vl 10, 14-22, 56-58 | The match key keeps only a-z, 0-9 and Bangla. Other scripts become empty, so unrelated items read as used and new style lines are dropped while the reply says Saved; removing one such line removes all with an empty key. C++ and C# both match C. Unicode forms are not normalized | Ours | M | Runtime-observed (local probe: Japanese after Arabic and C# after C++ 'Already used'; two forms of one Bangla letter 'All new'; second style line dropped) | Unicode-aware, normalized keys; reject empty keys |
| E2-VM4 | vl 29-44, 68 | get loses information: better is stored but never shown; past videos show only the last 5 titles (no items, date or job_id); only the last improve note; unfinished items lose their type | Ours | M | Confirmed | Return stored fields; a detail view per video |
| E2-VM5 | vl 42, 68, 86; vt 27, 32; pt 64-72; repo-tools.ts 23-32 | used and videos only grow. get output above 60,000 chars is cut (marked, no paging), losing the end of the used list, though check still sees all. Above 1 MB the contents API omits content, so every action would fail (same root as WP2-A rows 3-4; here the file grows by design). Today 12,818 bytes | Mixed | M | Confirmed code; failure at size Inferred, not tested | Paged get; split or archive; raw-media read |
| E2-VM6 | vl 77-88 | No correction path: done is irreversible and its items stay banned; no action edits or removes a used item or past video. drop deletes at once with no confirm. Recovery only by hand from claude-state git history | Ours | M | Confirmed | Undo/edit actions; keep dropped records recoverable |
| E2-VM7 | vl 71-76, 86; vt 12-23 | Reserved items cannot be updated. save ignores title, items, better and improve but still answers Saved, so words changed during a build leave a wrong used list | Ours | M | Confirmed | Allow item updates; reject ignored fields |
| E2-VM8 | vt 13-22; vl 50-59 | Weak validation: check without items answers 'All new.'; prefer with nothing writes and answers Saved; an empty item type and whitespace-only text are accepted | Ours | L | Confirmed; check case Runtime-observed (local probe) | Require fields per action; trim |
| E2-VM9 | vt 9, 15-22 | Own caps: text 200, type 20, job_id 32, items 30, add/remove 10. Over-limit input is rejected, not truncated, but this conflicts with the BRIEF no-own-limits rule | Ours | L | Confirmed | Raise or remove; chunk where needed |
| E2-VM10 | skills.ts 112; motion-styles.md 7, 34; skill-digests.ts 64; vl 29-44 | Skills say to check video_memory so palette, fonts, layout, camera path and scene order are not repeated, but there is no field or per-video view for them. Stored item types today are language items | Ours | L | Confirmed | Add a look record, or correct the texts |
| E2-VM11 | pt 222-227 | project_resume swallows every video memory error (bad JSON, rate limit, too large), so an unfinished video silently disappears from the resume text | Ours | L | Confirmed code; not reproduced | Show that video memory could not be read |
| E2-VM12 | src/__tests__/video-memory.test.ts | Tests cover pure rules only. No test of the handler, conflict retry, read/write errors, non-Latin keys or growth was found | Ours | L | Confirmed (search) | Mocked handler tests and Unicode cases |

Related, not counted again: D1 (claude-state is public, so titles, style lines and job_ids are readable; the tool description gives no warning and there is no secret check, so never put private data in them), C2 (claude-state writable by commit tools), WP2-A rows 1-2 (no retry, timeout or rate-limit detail), WP2-B 13 (key in URL).
Safeguards seen: writes carry the file sha, so a stale write is rejected; on 409/422 the state is re-read and the rules re-applied (3 attempts); read-only actions and rule errors write nothing; only a 404 reads as empty, other read errors and bad JSON fail instead of starting fresh; used or reserved items and a second unfinished video are refused; done requires improve; input is schema-bounded and never used in a path (fixed state file); the tool never reads or moves projects/_active.json and never calls autoLog.
Checked, no finding: authentication (the shared /mcp key check; no extra per-tool authorization, see C1/WP2-B 13), credential handling, pagination (single file), Worker CPU and subrequest use at the current size (a read and a write per attempt).

## WP2-E2 module 5: cloudflare/images.ts (2026-12-31)
Read on dev (15b5eaa): images.ts (all 26 lines), worker.ts (all 541), wrangler.jsonc, htmlspec.ts (only as the caller's schema and packer; NOT audited), render-html.yml, render-html-sharded.yml 20-135, ci.yml, pages.yml, a trigger search of all 13 workflows, render_html.py 58-112 and asset lines, render_stages.py asset lines, asset_manifest.py 1-80, videos/engine-explainer/ASSETS.json, HTML_RENDER.md, toolbox-doc.ts 50-82, src/video-repo.ts, package.json, both tsconfig.json files, budget.test.ts, project-tools.ts (autoLog, checkpoint). No workflow, runner, deployment, image generation, image request or storage write was performed; nothing is runtime-observed. im = cloudflare/images.ts, wk = cloudflare/worker.ts.

Traced data flow:
1. Upload: make_image (wk 326-353, behind the /mcp key) calls Workers AI flux-1-schnell, decodes the base64, makes id = randomUUID without dashes, then PUTs to the object IMAGES.idFromName(id) (wk 341-342). It is the only PUT caller found.
2. Store: im 12-16 puts key 'jpg', then sets an alarm 7 days ahead. make_image returns <origin>/img/<id>.jpg (and the picture when preview is true).
3. Read: GET /img/<id>.jpg needs no key (wk 511-515); im 17-19 returns the bytes; im 22-24 deletes all on alarm.
4. Use: render_html assets [{name,url}] -> packHtmlSpec (gzip + base64) -> workflow_dispatch payload -> render jobs download each url (render_html.py 74-84, 983; render_stages.py 157-163) -> the page loads the local assets/<name>, never the remote url.

| ID | File:lines | Finding, evidence and impact | Scope | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E2-IM1 | render-html.yml 69-72; render-html-sharded.yml 26-27, 76-79, 115-127; htmlspec.ts 103-107; wk 328, 511-515 | The image url is the only access control, and it travels inside the render payload, which is a step env value in a public repo. gzip + base64 is encoding, not protection: a reader of the run log could decode the url and fetch the picture within its lifetime. HTML_RENDER.md 25 warns that anyone with the link can open it; the make_image description does not. Impact is limited: these are AI pictures, and a picture used in a video is published anyway | Ours (printing step env is GitHub behavior) | L | Inferred (env config confirmed; no render log read; same printing was Observed for edit-media, E2-ED1) | Keep the payload out of step env (read the event file); warn in the tool description |
| E2-IM2 | videos/engine-explainer/ASSETS.json 2-3; videos/engine-explainer/video.html 235; scripts/asset_manifest.py 17, 69-70; render_html.py 74-84, 983; im 3, 14 | Urls expire after 7 days but are treated as durable. A project file committed 2026-12-13 (adcf70a) still points to two of them, and the manifest check advises 'keep the url' for make_image. No copy is kept and the download has no fallback, so re-rendering that page from those urls would fail, and the same pictures cannot be generated again (no seed, GAPS.md 30) | Ours | M | Confirmed code and dates; render failure Inferred (urls not requested) | Copy pictures that must last to a release asset or repo file; record the expiry; correct the manifest text |
| E2-IM3 | im 13-14, 22-24 | The image and its alarm are two separate writes (an await lies between them), and nothing else removes data. If setAlarm fails or the object resets between them, the image stays with no alarm; make_image reports an error and never returns the id, so only storage is used up. If alarm() fails through all platform retries (up to 6), a known url keeps working past 7 days. There is no sweep or list | Mixed | L | Confirmed code; triggers Inferred | Issue both writes without an await between them (atomic); store an expiry and check it on GET; reschedule after a failed delete |
| E2-IM4 | im 19, 22-24; wk 511-515 | Cache-Control 'public, max-age=86400' ignores the remaining lifetime, so a browser or other downstream cache may serve a copy up to a day after deletion (about 8 days). There is also no way to delete an image early. Cloudflare's Worker cache is opt-in and wrangler.jsonc does not enable it | Ours | L | Confirmed code; downstream caching Inferred | max-age no longer than the time left; an authenticated delete |
| E2-IM5 | wk 513, 518 | Only GET matches the image route, so HEAD on a live image answers 404 'Not found'. A HEAD link check would report it missing. The current downloader uses GET, so renders are not affected | Ours | L | Confirmed code; not executed | Accept HEAD |
| E2-IM6 | wk 512-515; im 17 | The public route returns the object's reply with no error handling. A storage or object error would surface as a generic platform error page, and the downloader does not retry (E2-AS8), so one transient error fails the render | Mixed | L | Confirmed code; trigger Inferred | Catch and answer 503 with Retry-After; retry in the downloader |
| E2-IM7 | src/__tests__; im; wk 511-515 | No test of ImageStore, the image route or make_image was found. CI typechecks, builds and dry-runs the Worker, so a change to storage, expiry or routing behavior would pass | Ours | L | Confirmed (search) | Mocked-storage tests for PUT, GET, 404, alarm and route validation |

Severity: M1 (IM2), L6. Status: IM2-IM7 confirmed by code or search (some triggers inferred as marked), IM1 inferred.
Related, not counted again: E2-AS8 (downloader), E2-ED1, E2-SH1 and E1-A1 (step env printing), D1 (public repo), WP2-B 11 (make_image caps), E1-K1 (no log entry for started work).
Adds to E2-AS12, not counted: cloudflare/toolbox-doc.ts 53-54 and 80, and the make_image description (wk 328), still steer agents to AI pictures for video. Texts were not changed.
Lead for the htmlspec audit, not counted: the whole render_html payload (page HTML and voice lines too), not only image urls, is a step env value in both render-html workflows.
Safeguards seen: PUT is not reachable from outside (the route forwards GET only; other methods end at 404, OPTIONS at 204); ids come from crypto.randomUUID (122 random bits), so guessing and collisions are not practical; the route regex and IMAGE_ID_RE both check the id; no endpoint lists images; one object per id, so deleteAll removes only that image and its metadata; each id is written once by the only caller, so retention is 7 days from creation and no overwrite or PUT/alarm race arises; with this compatibility date (2026-12-10, after 2026-02-24) deleteAll also clears the alarm; make_image catches PUT errors and checks the reply; Content-Type matches the documented model output (base64 JPEG); downloads are https only with a size cap.
Checked, no finding: project or session isolation (by design a bearer url with no owner key; another session needs the url); content and size validation in the object (the only writer is make_image with model output); platform size limits (Cloudflare lists 8 MB for key plus value in SQLite-backed objects; actual image sizes were not measured); Range and conditional requests (small images, one GET consumer); image urls inside generated HTML (the page uses local asset names).
Not verified: the deployed Worker version; account plan and quota use (including unauthenticated requests for random ids waking objects); Cloudflare request-log settings; real image sizes.
Platform sources: developers.cloudflare.com/durable-objects/platform/limits/, /durable-objects/api/alarms/, /durable-objects/api/storage-api/, /changelog/post/2026-02-24-deleteall-deletes-alarms/, /workers/cache/configuration/, /workers-ai/models/flux-1-schnell/.

## WP2-E2 module 6: cloudflare/htmlspec.ts (2026-12-31)
Read on dev (ae39f0e): htmlspec.ts (all 113 lines), worker.ts 1-300 and 355-492, src/job-guard.ts, src/video-repo.ts, project-tools.ts 60-351, repo-tools.ts 225-560, render-html.yml, render-html-sharded.yml, setup-render/action.yml, ci.yml, push triggers of all workflows (search), scripts/render_html.py (all 1188), render_stages.py (all 360), release_notes.py, page_ready.py, reuse_video.py, partial_render.py, chunk_plan.py, voice_edge.py, sound_gate.py, voice_chatterbox.py 40-103, 221-253 and 435-630, skills.ts 25-36 and 385-396, HTML_RENDER.md, HANDOFF.md; searches of tests, toolbox-doc.ts and skill-digests.ts. No workflow, runner, deployment or render was run and no Actions log was read; nothing is runtime-observed. hs = cloudflare/htmlspec.ts, wk = cloudflare/worker.ts, rh = scripts/render_html.py, rs = scripts/render_stages.py, ry = render-html.yml, sy = render-html-sharded.yml.

Traced data flow:
1. wk 256-268: render_html takes html or html_path (+ edits) and the HtmlSpecShape fields.
2. hs 92-111: parse, three extra checks, JSON, gzip, base64, 60,000 char cap.
3. wk 270-280: in-memory duplicate check, then dispatch with inputs job_id and payload. preview or reuse_video go to ry; all others to sy, with fallback to ry.
4. ry 69-72 and sy 26-27: the payload becomes an environment variable.
5. rh 39-62 load_spec (strict base64, gzip, 4,000,000 byte cap), used by ry and by every rs stage.
6. Assets are downloaded (rh 979-986, rs 157-163), voice is made, VOICE is injected into the page, Chromium renders it with all network blocked.
7. A publish job with contents: write creates release docuvideo-<job_id>; check_render and wait_render read it.

| ID | File:lines | Finding, evidence and impact | Scope | Sev | Status | Direction |
|---|---|---|---|---|---|---|
| E2-HS1 | ry 69-72; sy 26-27, 77-78, 116-117, 126-127, 178-179, 189-190, 196-197, 211-212, 252-253, 291-292; hs 103-111; wk 137 | The whole request is a step env value, and in sy a workflow-level env value, so every step of every job receives it. Runner logs print step env and the repo is public. gzip + base64 is reversible encoding, not protection. Exposed: full page HTML, voice script, asset, music and earlier-video urls (which can be signed or private links, including links to the owner's own clips) and any extra sfx fields, also for previews and failed renders that are never published. The description and workflow input say no secrets but not that the request becomes public | Ours (printing step env is GitHub behavior) | H | Env config confirmed; printing and public log access Inferred here (same printing was Observed for edit-media, E2-ED1) | Read the payload in the scripts from the event file (GITHUB_EVENT_PATH) instead of env, including release_notes; state the exposure in the tool description; owner decides about old logs |
| E2-HS2 | rs 251-254; sy 199-208, 219-224, 295-301, 325-327 | The sharded path publishes timeline.json on the release: every voice line with word times, all cue objects with extra fields, the music choice (the full url when music is a link) and the report. No code found deletes these releases (D14). The 1-day timeline artifact also holds page.html, downloaded assets and voice audio. The single-runner path publishes neither file | Ours | M | Config confirmed; public access Inferred | Publish a reduced file (no urls or extra fields) or keep it in a short-lived artifact; leave original assets out of artifacts where possible |
| E2-HS3 | hs 10-12, 94-96, 103-110; wk 246; skills.ts 28; skill-digests.ts 22 | The description and skills say the page may be 500 KB, but the request must also fit 60,000 base64 chars of gzip (about 45,000 compressed bytes). html_path does not help: the Worker reads the file and still sends it inline. No chunk or file path exists. The error says GitHub allows about 60,000; GitHub allows 65,535 for all inputs. Own caps (60,000; 500,000; 100 voice lines; 600 chars; 200 sfx; 40 assets) conflict with the BRIEF no-own-limits rule. Rejection is explicit, not truncation | Ours 60,000; GitHub 65,535 | M | Confirmed | Store large requests as a draft asset or repo file and pass a reference with a hash; state the real limit |
| E2-HS4 | hs 30-32, 45; rh 994-995, 1036-1040, 446-449; rs 111-149, 203-207 | Checks that could run at request time run only on the runner, after setup and voice generation. html only needs 1 character: DURATION and seek are not checked. music accepts any https url, but the runner requires .mp3, .wav, .ogg or .m4a. A simple mistake costs a whole run, and check_render returns only 'concluded: failure' with a link | Ours | M | Confirmed code; not reproduced | Check the url suffix and obvious page contract in packHtmlSpec; check the page before voice; return the failure reason |
| E2-HS5 | rs 138-146; rh 184-190; voice_edge.py 34-56; HTML_RENDER.md 14 | Final and draft renders speak edge lines through rh.tts directly, not edge_settings. style (rate, pitch, volume) and speaker are ignored for all Bangla lines, engine:'edge' and the Chatterbox fallback; a speaker line without voice gets the video voice. Previews and the single-runner path apply them, so the two paths differ, against the documented equal quality. The report does not say so | Ours | M | Confirmed code; audible result not run | Use edge_settings in stage_voice; add a path-parity test |
| E2-HS6 | rh 143-154, 202-207, 475-486, 911-913; voice_chatterbox.py 72-75, 481; hs 37, 88, 93; wk 247-255 | Accepted input is ignored or changed without notice: with the default Chatterbox engine, voice and line voice only select English (all en voices sound the same; only the speaker pitch limit is documented, skills.ts 390); sound_preset overwrites an explicit music_volume; unknown top-level and voiceover keys are dropped; style intensity outside 0.3-1.5 is clamped; an overlapping start is moved and speech sped up to 1.35x; redo without patch_video, and patch_video with preview or reuse_video, do nothing; a failed patch_video falls back to a full render with a runner-log line only. Bangla text with an English voice is not checked | Ours | M | Confirmed code; Bangla with English voice result Inferred | Reject unknown or conflicting fields, or list every ignored and changed value in the report; document that voice does not change Chatterbox |
| E2-HS7 | rs 46-58, 242-249; rh 997-1010, 1150 | The single-runner path lists blocked requests in the report; the sharded path aborts them without recording. A page that uses a CDN file, or an asset name not in the list, can finish a final render with parts missing and no notice | Ours | M | Confirmed code; not reproduced | Record blocked urls in the timeline stage and put them in the report |
| E2-HS8 | rh 1141-1151; rs 327 | report.txt is cut at 3,000 characters with no marker. Voice lines come first, so in long videos (dozens of lines) visual, layout, page error and blocked warnings are lost from the release notes. The Worker cuts again (WP2-B 8) | Ours | M | Confirmed code; not reproduced | Warnings first, mark cuts, attach the full report as a file |
| E2-HS9 | rs 111-137; rh 156-159 | Chatterbox failure falls back per voice shard, so one video can mix Chatterbox and edge voices, although the single-runner code falls back for every line to keep one voice. A FALLBACK line with a count is reported | Ours | L | Confirmed code; trigger Inferred | Fall back for the whole video, or fail and retry the shard |
| E2-HS10 | rh 725-737 | The injection pattern for head also matches header. In a page with no head tag but a header element, VOICE and the libraries are inserted there, so earlier page scripts do not see them | Ours | L | Confirmed code; not reproduced | Match head followed by space or '>' |
| E2-HS11 | hs 60-64, 91-96; rh 58-61 | Worker and runner validation differ: sfx items pass any extra fields with no size or type check and only html is size-checked, so a very compressible request can pass the 60,000 cap and then fail the runner's 4,000,000 byte cap. sfx requires at even when peak_at sets the time. redo pairs are not checked for start before end | Ours | L | Confirmed code; trigger Inferred | Check the JSON byte size in packHtmlSpec; type the extra fields |
| E2-HS12 | src/__tests__; scripts/test_*.py; ci.yml 41-45 | No test calls packHtmlSpec, the render_html handler or load_spec's limits. Python tests build their own payloads, budget.test.ts only reads htmlspec.ts as text, test_visual_inputs.py is not in CI (D15), and no test compares edge voice settings between the two render paths | Ours | L | Confirmed (search) | Round-trip test (packHtmlSpec output into load_spec), schema rejection cases, mocked handler test |

Severity: H1 (HS1), M7 (HS2-HS8), L4 (HS9-HS12).
Related, not counted again: E2-IM1 (image urls inside this payload), E2-ED1, E2-SH1 and E1-A1 (step env printing), D1 (public repo), D6 (no concurrency group), D13 (fail-fast, no retry), D14 (releases never deleted), E2-AS8 (asset download: no retry), WP2-B 2 (error cut to 500), 4, 5 (silent sharded fallback, possible double dispatch), 6 (in-memory duplicate guard), 7 (newest 100 runs), 8 (report cuts), 12 (no request-body limit), 14 and the OPEN cross-project logging incident (autoLog of render_html).
Noted, not counted: the earlier video fetched for reuse_video or patch_video (up to 1 GB) reaches ffmpeg without the protocol_whitelist and forced format used for music (reuse_video.py 36-43, 68-70; rh 585); abuse was not tested and the url comes from the caller. engine_ref selects the branch whose workflow runs, including its publish job; it needs push access to that branch (same family as C2, D12). Stale text: HANDOFF.md 24 and HTML_RENDER.md 26 name edge-tts only, though Chatterbox is the default.
Safeguards seen: nothing from the payload is interpolated into shell text (env only; matrix values are integers); publish checks job_id format; render jobs have read permission with persist-credentials off, and only publish can write; page network is limited to the page, lib/ and listed assets, with a dead proxy, WebRTC and WebSocket blocks; asset names are plain, unique file names, checked again on the runner; downloads are https only, including redirects, with a 25 MB cap; music files are read with a file-only protocol list and forced format; strict base64 and a bounded gzip read with an end-of-stream check, so no partial payload is accepted; UTF-8 round trip is correct by reading; VOICE JSON escapes '<'; missing voice lines or video chunks stop the render; sound_gate stops unknown, out-of-range or more than 300 cues before frames; query strings are removed from blocked urls in the report; the voice cache key covers text, style, speaker, rate and engine settings; the repo: test payload is refused on main, limited to examples/, and packHtmlSpec cannot produce it.
Checked, no finding: chunk order and coverage across shards (same bounds function, shard count stored in the timeline, chunk count checked); cross-job artifact isolation (artifacts belong to one run); shell and GITHUB_OUTPUT injection; asset path traversal; token exposure in the payload path (the Worker token is not sent to the runner).
Not verified: deployed Worker version; account plan, so Worker CPU time for gzip of large pages; log retention period; whether old render logs still exist; the Chromium sandbox setting used by Playwright on the runner; audible and visual results of HS5, HS6, HS9 and HS10; scripts/fx-*.js, toolbox.js, the sound, music and visual check modules and docker/render/Dockerfile were not read.

## WP2-F: context loading, limits, support files, checkpoint-size failure (2026-12-31)
Read on dev (681ab76): project-tools.ts (all), repo-tools.ts (all), onboard-tool.ts, src/onboard-lib.ts, src/guard.ts, src/trim-output.ts, budget.test.ts, account-tools.ts (limit search, gh_read), dev-tools.ts (limit and log search), worker.ts (wiring, list_toolbox, fetch), skills.ts (serving code, search), PROFILE, AGENT_CARD, POWERS, RULES, CAPABILITIES, HANDOFF, HANDOFF_DESIGN, GAPS, WEAK_POINTS, WAITING, GOAL, TRAPS, context/*, registry/repos.json, claude-state history, this file.
Method: read-only connector calls, plus a local clone of the public repo in the chat sandbox. The real project-tools.ts was bundled and run there with an in-memory, GET-only fetch mock to measure resume output; that run touched no live tool or state. No GitHub runner, workflow, render, deploy or checkpoint test was run.
pt = cloudflare/project-tools.ts, rt = cloudflare/repo-tools.ts.

### A. project_resume flow
Order of the reply: rows of this table, top to bottom (pt 331-344).

| Part | Source and branch | Limit |
|---|---|---|
| Active repo | registry/repos.json 'active'; dev, then GH_REF (main) | no cap |
| PROFILE | PROFILE.md; dev, then main | 2,500 chars, unmarked |
| AGENT_CARD + skill names | AGENT_CARD.md; dev, then main; names from the deployed code | card 2,600, unmarked |
| POWERS | POWERS.md sections 1-2; dev, then main | 2,600, unmarked |
| Unfinished video | claude-state:video/channel.json | one line |
| Plan, tasks, notes, report, next | claude-state:projects/<slug>.json | full; done tasks cut to 60 (marked, with pointer) |
| Decisions, log | same file | last 10, last 3 |
| Commits, changed files, CI | GitHub, control-center dev | 1-15 commits x 90 chars; 15 files (total shown); 20 check runs |
| Whole reply | rt ok() | 60,000 chars, marked, no paging |

Answers:
1. New session context: yes for the active project (plan, tasks, notes, report, NEXT), subject to F1, F3, F4.
2. Active project and repo: two independent pointers, nothing keeps them equal (WP1 7, C15). They agree today. The registry phase text ('setup: skills split + onboarding') looks old.
3. context/<repo>.md is not loaded (F5).
4. Reliable context loading: not enforced. The card shown by resume does not mention context/ (F5). In this session the server instructions arrived attached to a tool result; other clients were not checked.
5. Branches: support files from dev with main fallback, state from claude-state (F3, F16).
6. Errors: partly silent (F3), partly all-or-nothing (F4). See also E2-VM11.
7. NEXT and do-not-repeat: present and clear today; NEXT can be cut in large projects (F1).
8. Confirmed vs guess: free text only (F12).
9. History: last 10 decisions and 3 log lines; the rest is in the state file and git history (WP1 2, 3, 9).
10. Isolation: global pointer and missing repo identity (WP1 5-8, C7, C15, cross-project incident); not counted again.

### B. Registry and context inventory
registry/repos.json: 16 entries. context/: 3 (control-center, devbridge-bot, otp-telegram-bot); 13 registered repos have none. gh_repos on 2026-12-31: 20 repos (11 public, 9 private); 4 unregistered (C15 recorded 3; the fourth is Syrvexa-Core, dropped on purpose by 130a2ec3).
Cause: the first 15 entries were classified in one pass (22df3ccf, 2026-12-19). repo_onboard writes a context note only when it is run for a repo. devbridge-bot was onboarded with it (74c791bf); the control-center and otp notes exist through other commits. No file read says a repo may go without a note, or that it must have one.
Registry accuracy: the 'onboarded' line refers to the 12-19 set, which included Syrvexa-Core and not devbridge-bot; GAPS.md 85 records devbridge-bot without claude-exec.yml. Branches and claude-exec.yml in other repos were not re-checked (P3).

### C. Limits
Kind: Own = self-imposed in this code; Platform; Connector; Model.

| Limit | Where | Kind | On overflow |
|---|---|---|---|
| goal 2,000; plan 6,000; report 1,500; notes 25 x 300; decision, next, add_session_note 300; note 200; name 100; tasks 40 x 200 at start, 20 per add | pt 245-282 | Own | rejected before the handler, visible; nothing saved |
| total task count, done/doing/blocked arrays | pt 271-274, 300 | none | state and resume grow (F1) |
| log 40 x 200; decisions 30 | pt 47-50, 301 | Own | oldest dropped silently (WP1 2) |
| slug 60 | pt 45 | Own | silent (WP1 8) |
| resume PROFILE, AGENT_CARD, POWERS 2,500 / 2,600 / 2,600 | pt 188, 203, 235 | Own | silent |
| tool reply 60,000; error 800; GitHub detail 300 | rt 23-32, 56 | Own | reply marked; errors unmarked (WP2-A 1, 4) |
| write conflict: 3 attempts on 409/422 only; no timeout or other retry | pt 82-95 | Own | error returned |
| gh_read: 10 files, no line default, 60,000 reply | account-tools.ts 165-195 | Own | marked |
| repo_read, repo_search, repo_tree, repo_commit | see WP2-A 5-19 | Own / mixed | see WP2-A |
| command_result default view: first 20 + last 80 lines | src/trim-output.ts | Own | marked |
| MCP request body 4 MiB (SDK 1.32.2 default, not overridden) | SDK server/requestBody.js; worker.ts 528-531 | SDK default | HTTP 413 |
| Contents API read: full features to 1 MB; 1-100 MB raw/object only | GitHub docs | Platform | readJson would fail above 1 MB (WP1; not tested) |
| Contents API write 100 MB | GitHub changelog | Platform | error |
| Worker request body 100 MB (Free/Pro), memory 128 MB, CPU 10 ms (Free) / 30 s default (Paid), 50 subrequests (Free) | Cloudflare docs | Platform (account plan not checked) | error |
| tool result about 150,000 chars; tool call 240 s | Claude connector docs | Connector (documented, not tested) | - |
| model output and context per turn | - | Model, not verified | - |

The 60,000 reply cut is our own and is below the documented connector limit.
BRIEF conflicts: silent loss (log, decisions, three support-file loaders), own caps (all input rows). Fails visibly: input rejection, done-task cut, 60,000 cut.

Sources (accessed 2026-12-31): https://docs.github.com/en/rest/repos/contents ; https://github.blog/changelog/2022-05-03-increased-file-size-limit-when-retrieving-file-contents-via-rest-api ; https://developers.cloudflare.com/workers/platform/limits/ ; https://claude.com/docs/connectors/building

#### Maximum project_resume output
There is no true maximum: task count has no total cap (registry phase, video title and changed-file paths are uncapped too).
Measured for a schema-sized state: ASCII text; name 100, goal 2,000, plan 6,000, 25 notes x 300, report 1,500, next 300, 30 decisions x 300, 40 log lines x 200; 40 tasks x 200 (blocked, so not shortened); status planning; commits=15 with long subjects; 15 shown changed files with 100-char paths (assumed); current PROFILE, AGENT_CARD, POWERS, registry; no unfinished video.

| Section | chars |
|---|---|
| active repo | 114 |
| PROFILE | 2,542 |
| AGENT_CARD | 2,587 |
| skill names | 277 |
| POWERS | 1,849 |
| title + planning notice | 259 |
| PLAN | 8,036 |
| PROGRESS (40 tasks) | 8,705 |
| SESSION NOTES | 7,691 |
| REPORT | 1,537 |
| NEXT | 312 |
| DECISIONS | 3,064 |
| RECENT LOG | 653 |
| REPO | 3,205 |
| total | 40,831 |

With N tasks: about 32,158 + 217 x N (32,158 measured at N=0). The 60,000 cut starts at N=129; NEXT is lost at N=162; the SESSION NOTES heading at N=204. With smaller assumed sizes (goal 1,035, plan 3,687, report 1,152, 8 notes x 150, 10 decisions x 200, 60-char open tasks) NEXT is lost at about N=603. Real output today: 12,829 chars. Lengths are UTF-16 units; no token count is inferred.

### D. Support files (chars, dev 681ab76)

| File | chars | Loaded |
|---|---|---|
| PROFILE.md | 2,607 | resume, first 2,500 (106 trimmed chars lost) |
| AGENT_CARD.md | 2,587 | resume, whole (test limit 2,600) |
| POWERS.md | 2,365 | resume, sections 1-2 |
| RULES.md | 10,466 | on demand |
| CAPABILITIES.md | 51,249 | on demand |
| HANDOFF.md / HANDOFF_DESIGN.md | 12,813 / 5,316 | on demand |
| GAPS.md / WEAK_POINTS.md | 17,247 / 9,160 | on demand |
| WAITING.md / GOAL.md / TRAPS.md | 4,492 / 2,428 / 2,659 | on demand |
| context notes | 253 / 342 / 263 | on demand |
| all root *.md | 232,827 | never whole |

Skill loading is selective (names in resume; digest by default, ':full' for the whole body; list_toolbox caps 5 per call and names the rest): full text stays retrievable. file-skills.ts was not audited.
The support documents searched use no file:line references; AUDIT.md references for pt and rt match where rechecked.
GAPS and WEAK_POINTS are broadly used for their stated categories.

### E. The approximately 22,000-character checkpoint failure
Conclusion: NOT EXPLAINED. Root cause unknown. No record of the incident (date, error text, what was counted) was found by searching branch files, commit messages on all branches and claude-state history.

Path traced: (1) Claude emits the arguments; (2) the SDK reads the body (4 MiB) and validates with zod (pt 269-283; a failure returns 'Input validation error' and the handler never runs; unknown argument names are expected to be stripped silently: Inferred, not tested); (3) resolveSlug, devSha; (4) readJson (contents API, Base64 decode, parse); (5) fn mutates; (6) JSON.stringify(data, null, 1); (7) TextEncoder; (8) b64enc in 32 KB chunks, btoa; (9) PUT with sha; ghJson throws 'GitHub <status>...' on error; (10) a short confirmation is returned (the state is not echoed).

Evidence:
- claude-state history holds 149 'state:' writes of project files above 22,000 bytes, all engine-emotion-and-range; largest 25,401 bytes (3b03f56, 2026-12-16). Serialization, Base64, PUT and GitHub handled files of that size. This does not test a single 22,000-char argument.
- With the schema as read, one project_checkpoint call carries at most 20,200 chars in all string fields together (6,000+1,500+7,500+300+300+300+200+4,000+100), and any one field above its cap is rejected. project_start can carry 23,600. plan and report have had these caps since d940363b (2026-12-13).
- Largest values ever stored: goal 1,035, plan 3,687, report 1,152, 47 tasks, 24 notes.
Unverified hypothesis: the report may refer to one oversized field rejected at step 2, or to a limit before the server (model output, connector). No record supports either.
Base64 size: 22,000 ASCII chars is about 29,336 Base64 chars; Bangla is 3 bytes per char, about 88,000. Both are far below the documented platform size limits above.

Proposed future acceptance test (NOT run; needs owner approval): an isolated copy of the Worker or a test double, writing to a disposable repo and branch, never claude-state; payloads of 6,001, 22,001 and 100,000 chars in ASCII and Bangla, plus a failed second part for multipart; record the layer that rejects and the exact error, and compare a SHA-256 of the read-back with the input. Under today's schema the BRIEF's above-22,000 test cannot pass through project_checkpoint.

### New findings
Scope is 'ours' for all. Severity: H1, M8, L7.

| ID | File:lines | Observed behavior and evidence | Impact | Sev | Status | Direction | Related |
|---|---|---|---|---|---|---|---|
| WP2-F1 | pt 150-180, 300; rt 23-32 | Task list has no total cap and sits before notes, report and NEXT; the cut removes the end. Measured above | A large project loses commits/CI, log, decisions, then NEXT (marked, not pageable) | H | Confirmed (local run); not reached today | Put NEXT and notes first; page or summarise tasks | WP2-A 4, WP1 1 |
| WP2-F2 | RULES.md 18 | Orders one repo_read of 8 files = 110,688 chars against a 60,000 cut: CAPABILITIES partial; HANDOFF, GAPS, WAITING, WEAK_POINTS, GOAL absent. Contradicts AGENT_CARD 33, server instructions, HANDOFF_DESIGN ('never whole') | An agent following RULES misses five files | M | Confirmed (computed from current files) | Align RULES with read-on-demand | WP2-A 4 |
| WP2-F3 | pt 184-219, 230-239 | Loader errors are swallowed: fall back to main (possibly older) or vanish. Invalid registry JSON in the local run removed the ACTIVE REPO header with no message | A new session cannot tell that context is missing or stale | M | Confirmed | Show which file and ref failed | E2-VM11 |
| WP2-F4 | pt 331-348 | Any other error (transient GitHub failure, corrupt state, pointer to a missing project) returns only the error: profile, card and powers are not returned | A new session gets no rules or guidance | M | Confirmed code | Always return the static context; name the failed file | WP2-A 2 |
| WP2-F5 | pt 209-219; AGENT_CARD.md; RULES.md 46-48; context/ | resume never reads context/<repo>.md; card and server instructions do not mention it; 13 of 16 have none. context/otp-telegram-bot.md 6 sends open items to project_resume, but that state was removed (f66c032e) | Repo-specific rules can be skipped; a dead pointer | M | Confirmed | Load or link the note of the project's repo; decide which repos need one | C9-C11, WP1 7 |
| WP2-F6 | RULES.md 48; pt 117-118, 342-348 | Says to switch repo with project_resume name=<repo>. name is a project slug: a repo name with no such project gives 'not found'; the registry active repo does not change | The documented switch does not work as written | M | Confirmed code | Correct the text or add a repo argument | WP1 8, C15 |
| WP2-F7 | pt 44-46, 118 | A name with no a-z or 0-9 (for example Bangla) slugifies to a time-based value that differs between calls (function executed locally) | Such a project cannot be found again by name | M | Confirmed | Stable Unicode-aware slug, or require the returned slug | WP1 8 |
| WP2-F8 | pt 261-263, 319, 343 | Pointer write failures on named checkpoint/resume are swallowed; project_start reports failure although the project was saved | Later auto logs can go to another project, unnoticed | M | Confirmed code; trigger not observed | Report the pointer result | WP1 5-6, incident |
| WP2-F9 | CAPABILITIES.md index, A1, A8, A18; GAPS.md 90 | Trusted section A is stale: trimmed output given as 60+200 lines (code: 20+80); lists the removed live page; A18 is unit/CI only and says 'not shipped' (WAITING.md 17 records the ship); gh_repos 15 (now 20); log 'about an hour' vs minutes; index omits A19, A20; A21 sits after the section C heading | Agents are told to trust A without retesting | M | Confirmed | Separate documentation task | - |
| WP2-F10 | pt 287, 313 | Every checkpoint sets last_sha to the current dev head, whether or not the caller looked at the new commits | Unreviewed work stops showing as 'Changed since' | L | Confirmed code | Record what was reviewed | WP1 7 |
| WP2-F11 | pt 117-127, 158-180 | resume does not list other projects; names appear only when no pointer exists. 8 project files today | A new session does not see paused or planned work | L | Confirmed | One-line project index | WP1 4-5 |
| WP2-F12 | pt 25-32 | Decisions and notes are bare strings: no date, source or verified flag | Old guesses can read like facts | L | Confirmed | Dated, labelled entries | BRIEF labels |
| WP2-F13 | RULES.md 34, 41, 47, 50; server instructions; AGENT_CARD.md 30; registry 'onboarded' | Ship rule differs (on green CI vs only after asking the owner); Syrvexa-Core still named after removal from the registry; 3a says other-repo tools were never used; onboarding note outdated | Conflicting instructions | L | Confirmed | One owner-approved text | C3-C4 |
| WP2-F14 | WAITING.md 11-15 | skills-addition 'STARTED 10/12' (state removed 12-22), capcut 'STARTED' (finished 12-14), engine-detail-upgrade 'planning, no editing' (finished 12-15) | A new agent may restart or misreport work | L | Confirmed (claude-state history) | Owner-approved update; keep his lines | RULES 3b |
| WP2-F15 | HANDOFF_DESIGN.md 6-28 | 12-16 sizes are far off (CAPABILITIES 42,813 to 51,249; GAPS 9,655 to 17,247; AGENT_CARD 1,861 to 2,587; all md 160,214 to 232,827); startup target 4,000 vs 12,829 measured today | Planning from old numbers | L | Confirmed | Re-measure or mark historical | - |
| WP2-F16 | claude-state tree | The state branch still carries old code, workflows and support files (HANDOFF.md 3,119 bytes vs 12,813 on dev) | Reading ref claude-state returns stale documents | L | Confirmed; loaders do not read them | Keep only state there, after approval; delete nothing now | D1 |

Expansion of WP1 9 (not counted): PROFILE.md now exceeds its cut, so the end of the GAPS/WEAK_POINTS rule is missing from every resume; no test guards PROFILE size.
Expansion of WP1 1 (not counted): the 20,200-char checkpoint ceiling in E.

### Safeguards seen
resume without name only reads; over-limit input is rejected, not cut; unknown task ids and a full note list are reported; the done-task cut is marked with where to read it; long replies say how much was cut; writes carry the file sha with bounded conflict retry; paused projects give a short notice; 'Changed since last checkpoint' and a visible 'live repo check unavailable' line exist; a failed state read other than 404 errors instead of starting empty; AGENT_CARD and POWERS sizes are tested; skill full text stays retrievable; no workflow file on claude-state is triggered by a push there, so checkpoints start no job.

### Not verified
Deployed Worker version (dev and main differ only in docs; deploy not checked); account plan; model and connector limits in practice; how other clients treat server instructions; other repos' own context files, branches and workflows; file-skills.ts and skill text; the original 22,000-character report.

## P2: existing project-state audit (2026-12-31)
Read: all 8 files in claude-state:projects/ at ffc8ba1 (complete), _active.json, claude-state history, video/channel.json (selected lines), WAITING.md, registry/repos.json, context/*, support files. Branch heads and commit metadata only for other repos (cover-stock, devbridge-bot, cartoon-assets, Fusiondrop). No run_command, workflow, deploy, state edit or source change. dev at read time: 384f72c. Files below are claude-state:projects/<slug>.json unless named.

### Inventory
All dates are 2026 (UTC). T = tasks done/total; D, L, N = decisions, log entries, session notes. 'name' equals slug except master ('Master Ecosystem Organization') and serious-update-note (Bangla suffix).

| Slug | Goal (short) | Status | Created / updated | T | D/L/N | Latest log entry | Owner action pending |
|---|---|---|---|---|---|---|---|
| builder-library | 3D videos from ready parts | planning | 12-27 / 12-27 | 0/2 todo | 0/8/8 | 12-27 15:48 sample run | discuss scope, say start |
| client-dev-telegram-bot | client/developer Telegram bot | active | 12-23 / 12-24 | 18/18 done | 16/36/14 | 12-24 08:10 ship | check build, OWNER_ID, 2-account test, previews fix |
| cover-stock-update | matching-search app, APK | paused | 12-30 / 12-30 | 0/7 todo | 2/30/15 | 12-30 17:51 (another project's entry) | resume or not; X7 Pro, 15 Fusion, signing key |
| creative-engine-upgrade | premium video engine | active | 12-24 / 12-28 | 5 done, 1 doing | 10/40/21 | 12-28 16:04 ship (Fusiondrop) | missing-sheet rule; ear check |
| master-ecosystem-organization | multi-repo management | active | 12-30 / 12-31 | 2 done, 10 todo | 3/30/6 | 12-31 04:00 commit | none for audits; architecture review later |
| polishing | lower token cost | active | 12-22 / 12-22 | 9/9 done | 4/15/3 | 12-22 18:03 ship | answer 'remove?' |
| serious-update-note | high quality 2D video | paused | 12-29 / 12-30 | 1 done, 1 blocked, 3 todo | 0/3/2 | 12-30 05:51 ship | resume only by name |
| video-channel-memory | memory for video work | active | 12-23 / 12-23 | 4/4 done | 1/35/4 | 12-23 12:43 render | plan first 'Fix the Mistake' video |

Reports: builder-library has none; the other seven separate verified from unverified work. Plans still describe the intended project except where a finding says otherwise. Task notes: none of the task entries carries a note field.

### Consistency per project
| Slug | Real state | Status vs tasks | Tasks vs report | next vs latest notes/decisions |
|---|---|---|---|---|
| builder-library | planning | agrees | no report; sample task stale (PS10) | agrees |
| client-dev-telegram-bot | waiting for owner | no waiting status (PS7) | report stale (PS5) | agrees on owner testing |
| cover-stock-update | paused | agrees | disagrees (PS1) | conflicts (PS3) |
| creative-engine-upgrade | development, idle since 12-28 | agrees | stale on ship (PS4) | stale on ship (PS4) |
| master-ecosystem-organization | in development | agrees | agrees | agrees |
| polishing | waiting for owner | no waiting status (PS7) | agrees | agrees |
| serious-update-note | paused; task 2 blocked, reason not recorded | agrees | agrees | agrees |
| video-channel-memory | waiting for owner | no waiting status (PS7) | agrees | stale (PS11) |

Other WAITING.md entries have no current state record. Kaggle and voice-research still sit under 'Waiting' but line 33 marks them dropped.

### Repository association and last_sha
All 8 stored SHAs exist in control-center and are ancestors of dev. For work done in another repo the value says nothing about that repo (extends WP1 7 / WP2-F10, not counted).

| Slug | Target repo (evidence) | last_sha | Behind dev 384f72c | Heads seen |
|---|---|---|---|---|
| builder-library | control-center, branch sample-village (plan) | 4b77acb | 64 | sample-village efb688a, as logged |
| client-dev-telegram-bot | devbridge-bot (decisions) | 66a85f8, a control-center docs commit | 334 | main 9203ac8, dev 1d241d3 |
| cover-stock-update | cover-stock (goal) | 0b84306, a control-center commit | 16 | dev 8df6a95 as logged, main 9ad8b92 |
| creative-engine-upgrade | control-center (goal) | d65f7f8 | 50 | main holds 9a737e2 and 8034237 |
| master-ecosystem-organization | control-center (goal) | 384f72c | 0 | dev head |
| polishing | control-center (log, plan) | 3e061f2 | 349 | - |
| serious-update-note | cartoon-assets (notes) + control-center | 8e6199a, control-center | 17 | cartoon-assets dev deef2ba, as reported; repo not in registry |
| video-channel-memory | control-center; imports from english_short_video_maker | 3970df3 | 347 | - |

### WAITING.md and registry cross-check
- Started state that was removed: skills-addition, capcut, engine-detail-upgrade (WP2-F14, not counted again); faster render (P2-PS13).
- Waiting with a state record: builder-library (P2-PS13). later-upload-and-web-testing had a paused record until the 12-22 cleanup; WAITING.md line 9 keeps it.
- Possible overlap (Proposed, owner to judge): builder-library and creative-engine-upgrade (both rich 3D video); master-ecosystem-organization continues the aim of the removed engine-multi-repo; polishing shares the token-cost theme.
- One work, two names: client-dev-telegram-bot and repo devbridge-bot.
- Stale, owner review: client-dev-telegram-bot, polishing, video-channel-memory (7 to 9 days without update).
- 8 state files and 16 registry entries count different things; not an inconsistency. Unregistered repos: already C15 / WP2-F B.

### Historical state
- Removals found are deliberate and labelled: 'finished: <slug>' (status done), pro-video-engine (user request, 03e9594), ninja-runner (cancelled, 484bfa8), owner cleanup of 22 records (f66c032, 'Sajib 12-22').
- Every project the active pointer named after the cleanup is either present or has a 'finished:' commit. Pointer history was read back to 2026-12-11 04:50; no accidental loss was found in that range. This does not prove none exists.
- serious-update-note decisions, notes and log were pruned on owner request (32414e2, 0ba9993); older versions stay in git history.
- creative-engine-upgrade is the only record at the 40-entry log cap; older entries are only in git history.

### Findings
Severity: H1, M6, L7.

| ID | File:lines | Project | Evidence | Impact | Sev | Status | New or extension; related | Suggested next action |
|---|---|---|---|---|---|---|---|---|
| P2-PS1 | cover-stock-update.json 8-44, 100-101 | cover-stock-update | All 7 tasks todo; report, log and cover-stock dev show build work and imported data. Plan still says batch group/type unconfirmed; notes 88-97 confirm | A resuming agent may redo work, including task 3 'remove old data' over newly loaded owner data | H | Confirmed | New | On owner resume, reconcile tasks and plan with cover-stock before any edit |
| P2-PS2 | claude-state history: a removed otp project record (before f66c032); line withheld on purpose | otp-telegram-bot (removed) | A session note in the public branch history contains a password-like string the owner once typed (noted there as invalid and to be changed) | Readable by anyone; risk if reused anywhere | M | Confirmed present; current use not verified | New; D1, C2 | Owner checks it is used nowhere. No history rewrite without approval |
| P2-PS3 | cover-stock-update.json 45-49, 88, 100 | cover-stock-update | The decision on line 46 (data only until told) conflicts with line 47 (build APK said); note 88 and plan still say collect only; next says check a build. The pause exists only as status and commit 0c946ce message, with no decision, note or new next | Resume by name shows instructions to continue; build permission unclear | M | Confirmed; owner decision needed | New | Owner states whether build permission still stands and why paused |
| P2-PS4 | creative-engine-upgrade.json 52, 120 | creative-engine-upgrade | Report says warnings not shipped to main and ship is left; next asks to ship 9a737e2. main already contains 9a737e2 and 8034237 | Owner may be asked again; report misleads | M | Confirmed (compare); deployed Worker not verified | New | Re-verify shipped state at next project session |
| P2-PS5 | client-dev-telegram-bot.json 101-118, 158-175 | client-dev-telegram-bot | Report: main 18c4867, /start fails, D1 not verified. Decisions and repo: main 9203ac8, tables seen in a screenshot. Notes 159, 164, 166-171 are superseded ('do not code until', 'not shipped') | A new agent may chase a fixed fault or refuse to code | M | Confirmed stale; live bot behaviour not verified | New | Owner test result, then refresh report and notes |
| P2-PS6 | creative-engine-upgrade.json 87-94; serious-update-note.json 40-41 | both | creative log holds Fusiondrop work (9c84ba4, dad7e39, merges b687e1e, 1858b02) while at the 40 cap; paused serious log got control-center entries at 05:49 and 05:51, after its 05:45 pause | Misattributed history; real entries pushed out; paused records still written | M | Confirmed | Extension of WP1 6 and the incident; not a new defect | Keep lines; fix with project/repo-aware logging later |
| P2-PS7 | project-tools.ts 27, 281, 315-317 (dev) | client-dev, polishing, video-memory | No status for 'work done, waiting on owner'; done deletes the record. Three records show active with all tasks done | Active does not mean being developed | M | Confirmed | Extension of WP1 4; BRIEF lifecycle | Include review/completed/archived states in design |
| P2-PS8 | cover-stock-update.json 60-65; repo cover-stock | cover-stock-update | Branch claude-fix (4b82bf7) is 5 ahead, 10 behind dev and changes stock/order screens the plan removes. Notes, next and report do not mention it | Unclear whether work is superseded or unmerged | L | Confirmed divergence; intent not verified | New | Owner decides; delete nothing now |
| P2-PS9 | creative-engine-upgrade.json 97-119 | creative-engine-upgrade | Notes keep superseded instructions (104 'do not start', 113 waiting for ship yes, 115-117 no final yet although video records show done). Plan M4 lists styles later dropped | Old instructions can be followed again | L | Observed | New; WP2-F12 | Prune at next session, history keeps originals |
| P2-PS10 | builder-library.json 8-19, 33-42 | builder-library | Sample task todo although notes say sent and reviewed; planning stage rejects done/doing (project-tools.ts 291); notes keep 'job running' ids and call creative-engine paused (it is active) | Task list and notes understate or contradict work | L | Confirmed | New | Settle at the planning talk |
| P2-PS11 | video-channel-memory.json 33, 79 | video-channel-memory | next and report: live test pending. video/channel.json history has tool-format commits (start, save, done, prefer) from 12-23 to 12-28 | Stale record; tool may be re-tested needlessly | L | Observed use; no formal test recorded, none run now | New | Owner confirms, then refresh next |
| P2-PS12 | polishing.json 82 | polishing | Note asks to raise a PROFILE vs INSTRUCTIONS video-question conflict; both now say ask once | Owner may be asked a settled question | L | Observed | New | Verify when closing polishing |
| P2-PS13 | WAITING.md 19, 40-45 | faster-render, builder-library | 'Faster render' listed as not started; faster-render with the same goal ran and finished (9b78b85). builder-library 'not started, after visual-engine-v2': that finished (0360704) and a planning record exists | A new agent may restart finished work | L | Confirmed | Extension of WP2-F14 | Owner-approved WAITING update; keep his lines |
| P2-PS14 | history before f66c032; gh repo list | otp-telegram-bot, engine-multi-repo (removed) | otp record removed with 5 open tasks and status active; not in WAITING.md. engine-multi-repo recorded that the owner would delete repo video-engine; it still exists and no current owner-action list names it | Open work and owner actions live only in history | L | Confirmed; removal itself intentional | Extension of WP2-F5 | Owner says whether to list them in WAITING.md |

### Healthy states and safeguards
- Active pointer names master-ecosystem-organization.
- serious-update-note is clearly paused (status, next, notes agree); master, polishing and builder-library status and next agree.
- resume without a name gives only a short notice for a paused project.
- polishing and video-channel-memory both say not to clean polishing without the owner's yes.
- No match for common token/key patterns in current claude-state projects (pattern search only, not a full secret review).

### P2 not verified
Live bots, APKs, build runs, deployments, render jobs and links; whether old job ids still resolve; cartoon-assets and cover-stock file content; pointer history before 12-11 04:50; every individual historical state write.

## P3: repository ecosystem inventory (2026-12-31)
The owner answered questions from this inventory afterwards: see 'Owner decisions after P3' at the end. The findings below are kept as recorded.
Read at control-center dev b804259, claude-state e49105d. Sources: gh_repos for all five profiles; public GitHub metadata API and read-only clones for the 11 public repos (nothing from them was run); gh_tree, gh_read, repo_git for private repos; registry/repos.json, context/*, WAITING.md, projects/*, wrangler.jsonc, account-tools.ts. No workflow, run_command, build, deploy, setting or source change.

Labels: Confirmed, Observed, Not verified, Proposed. Accounts: MAIN = hmsojibol999-commits. The four extra accounts are written as their profile IDs GH_TOKEN_2..5 (secret names, not values) because their usernames were not found on dev or claude-state and this file is public; gh_repos shows the mapping.

Correction: C15 says the registry listed 17 repos. registry/repos.json has 16 entries (WP2-F B already says 16). The C15 row is left unchanged.

### Account overview
| Profile | Public | Private | Total | Registered |
|---|---|---|---|---|
| MAIN | 11 | 9 | 20 | 16 |
| GH_TOKEN_2 | 0 | 3 | 3 | 0 |
| GH_TOKEN_3 | 0 | 1 | 1 | 0 |
| GH_TOKEN_4 | 0 | 1 | 1 | 0 |
| GH_TOKEN_5 | 0 | 1 | 1 | 0 |
| All | 11 | 15 | 26 | 16 |

All five tokens answered. No repo was flagged archived or fork. Default branch is main for all 26. gh_repos lists only repos owned by each account.

### Inventory: identity (Confirmed unless noted)
Dates are 2026. 'head' is the default-branch commit.

| Repo (MAIN unless prefixed) | Vis | head | Other branches |
|---|---|---|---|
| control-center | public | f2e7737 12-30 | dev b804259 (12-31), claude-state e49105d, sample-village, video-rules, backup/pre-docuvideo, fix-analyze, test-16-jobs, test-circle, test-circle-chunk, test-circle-data |
| video-engine | public | c527317 12-20 | dev 406922c |
| cartoon-assets | private | e1109d5 12-29 | dev deef2ba (12-30, ahead 29) |
| cover-stock | public | 9ad8b92 12-19 | dev 8df6a95 (12-30, ahead 10), claude-fix 4b82bf7, claude-design 4629202 (contained in dev) |
| devbridge-bot | private | 9203ac8 12-24 | dev 1d241d3 |
| otp-telegram-bot | private | 21d1bd3 12-21 | dev 7ed2a58 (behind main 6) |
| Fusiondrop | public | 1858b02 12-28 | dev dad7e39 |
| english_short_video_maker | public | 678c3df 12-19 | dev same; state bdf2960 (12-26) |
| NovaArena | public | 836c153 12-19 | dev same; sakurawalk-test c5dfa77 (11-30) |
| ninja-runner | private | ce21d44 12-22 | none |
| Syrvexa-Core | private | ab2ee50 12-20 | dev e6bb2bd (behind main 3) |
| Syrvexa-Text-Tools-Bot | private | e119f6c 12-19 | dev same |
| Syrvexa-Movie-series-Downloader-Bot | private | 3de429e 12-19 | dev same |
| e_commerce_website | public | f538a5f 12-19 | dev same |
| ultimate_engine- | public | f4d3aa4 12-19 | dev same |
| lockdot | public | b5253a8 12-19 | dev same |
| auto-click-app | private | b39c8bc 12-19 | dev same |
| reminder_app | public | a4e9d3a 12-19 | dev same |
| my_music_player | private | f858cba 12-19 | dev same |
| Offline-llm-test | public | 92d1c8c 12-19 | dev same |
| GH_TOKEN_2/SYRVEXA | private | hash not verified; updated 10-04 | no dev |
| GH_TOKEN_2/Movie-series-bot | private | hash not verified; updated 09-20 | no dev |
| GH_TOKEN_2..5/mcp-access-test (4 repos) | private | hash not verified; updated 12-27 | not verified |

Repository descriptions: of the 11 public repos only video-engine has one. Private descriptions: not verified (the tools do not return them).

### Inventory: content, registry, class
Docs = root files seen. WF = workflow files (default branch unless noted). Reg = in registry/repos.json. Ctx = context/<repo>.md. No in-repo CONTEXT, AGENTS or CLAUDE file was found in the public repos.

| Repo | Purpose (from README or files) | Docs | WF | Reg | Ctx | Class and evidence |
|---|---|---|---|---|---|---|
| control-center | MCP Worker, tools, skills, project state | README, HANDOFF and others | 13 | yes | yes | Active: commits 12-31, active project |
| video-engine | Copy of the render pipeline | README, HANDOFF, docs | 9 | no | no | Unknown: split not in use (RI4) |
| cartoon-assets | Art and code for the 2D story video | README, HANDOFF (dev) | claude-exec, gaze-stills (dev) | no | no | Paused: serious-update-note |
| cover-stock | Offline accessory inventory app (Flutter) | README, HANDOFF | build, claude-exec | yes | no | Paused: cover-stock-update |
| devbridge-bot | Client and developer Telegram bot | README | ci | yes | yes | Maintenance: tasks done, owner test pending (P2) |
| otp-telegram-bot | Telegram OTP bot | README | claude-exec | yes | yes | Unknown: project record removed (P2-PS14) |
| Fusiondrop | Android file transfer app | README, HANDOFF | build, claude-exec | yes | no | Unknown: commits 12-28, no project record |
| english_short_video_maker | English short video builder ('WordClip Studio') | README, README_BN, HANDOFF | 7 | yes | no | Unknown: state branch build 12-26 |
| NovaArena | Godot prototype 'Sakura Walk' (RI3) | README, HANDOFF, BUILD_REPORT | android, claude-exec | yes | no | Sample: README calls it a prototype |
| ninja-runner | Godot endless runner | README | apk | no | no | Historical: project cancelled (484bfa8, P2) |
| Syrvexa-Core | Multi-tenant Telegram bot platform | README | ci, claude-exec | no (dropped 130a2ec) | no | Unknown (RI1) |
| Syrvexa-Text-Tools-Bot | Telegram text tools bot | README, change logs | claude-exec | yes | no | Unknown |
| Syrvexa-Movie-series-Downloader-Bot | Movie and series Telegram bot | README | claude-exec | yes | no | Unknown |
| e_commerce_website | Web store ('RIHAM Store') | README, HANDOFF, HANDOFF_BN | claude-exec | yes | no | Unknown |
| ultimate_engine- | Browser coding workspace ('Shadow-Grid') | README, handoff/ | claude-exec | yes | no | Unknown: handoff/STATUS says unfinished |
| lockdot | Android device monitor ('DevicePulse') | README, HANDOFF | android, claude-exec | yes | no | Unknown |
| auto-click-app | Android workflow runner ('StepFlow') | README, HANDOFF | android, claude-exec | yes | no | Unknown |
| reminder_app | Android reminder app ('RemindMe') | README, HANDOFF | build-apk, claude-exec | yes | no | Unknown |
| my_music_player | Offline music player ('MyPlayer') | README, FEATURE_CHECKLIST | build, claude-exec | yes | no | Unknown |
| Offline-llm-test | Title-only README | README | claude-exec | yes | no | Sample |
| GH_TOKEN_2/SYRVEXA | Same project as Syrvexa-Core (RI1) | README | none | no | no | Unknown |
| GH_TOKEN_2/Movie-series-bot | Same project as the MAIN movie bot (RI1) | README | none | no | no | Unknown |
| GH_TOKEN_2/mcp-access-test | Access test | README | none | no | no | Sample (WAITING.md 44) |
| GH_TOKEN_3..5/mcp-access-test (3) | Access test | README | test.yml | no | no | Sample (WAITING.md 44) |

Class totals (26): Active 1, Maintenance 1, Paused 2, Historical 1, Sample 6, Unknown 15. No deployment status is inferred.

### Project to repository mapping
No project record has a repo, repository or account field (searched all 8), so every mapping rests on free text.

| Project | Status | Repository | Evidence | Note |
|---|---|---|---|---|
| builder-library | planning | control-center (branch sample-village) | plan (P2) | |
| client-dev-telegram-bot | active | devbridge-bot | decisions, log | names differ |
| cover-stock-update | paused | cover-stock | goal | names differ slightly |
| creative-engine-upgrade | active | control-center | goal | log also holds Fusiondrop commits 9c84ba4, dad7e39 (in Fusiondrop, not in control-center; P2-PS6) |
| master-ecosystem-organization | active | control-center | goal | |
| polishing | active | control-center | plan, log (P2) | |
| serious-update-note | paused | cartoon-assets + control-center | notes, report | cartoon-assets unregistered |
| video-channel-memory | active | control-center; imports from english_short_video_maker | task list | |

Six projects share control-center. 21 of the 26 repos are neither a project target nor an import source. No mapping was found to be wrong; none was changed.

Names that invite a wrong target: Syrvexa-Core / SYRVEXA; the two movie bots; control-center / video-engine; NovaArena / Sakura Walk; client-dev-telegram-bot / devbridge-bot / otp-telegram-bot; cover-stock-update / cover-stock.

### Registry and context coverage
All 16 registered repos exist under MAIN. context/ has 3 files (control-center, devbridge-bot, otp-telegram-bot), all matching an entry; 13 entries have none (WP2-F5). Not registered (10): cartoon-assets, ninja-runner, video-engine, Syrvexa-Core and the 6 extra-account repos. No duplicate entry. The 'active' phase text still looks old (WP2-F B). The 'onboarded' line says all 15 have claude-exec.yml and dev: true for the public repos; devbridge-bot lacks claude-exec.yml (GAPS 85). No listed repo was inaccessible.

### Findings
Severity: H1, M5, L3.

| ID | Repo or file | Evidence | Impact | Sev | Status | New or extension | Suggested next step |
|---|---|---|---|---|---|---|---|
| P3-RI1 | Syrvexa-Core, GH_TOKEN_2/SYRVEXA; both movie bots | SYRVEXA: same README opening and 677 lines, first 40 listed paths and sizes equal to Syrvexa-Core (253 vs 258 files; full equality not verified). Movie-series-bot: all 27 files have the same path and size as in the MAIN repo, which adds 2 (content hashes not compared). RULES.md 50 says Render auto-deploys Syrvexa-Core main (live setting not verified) | Edits or a deploy may target the wrong copy | H | Observed; authoritative copy not verified | New | Owner names the real copy of each; delete nothing |
| P3-RI2 | registry/repos.json | 16 entries against 26 repos; 10 unregistered; entries have no account field; the name mcp-access-test exists in 4 accounts | A repo name alone does not identify a repo; 6 repos are outside the inventory | M | Confirmed | Extension of C15, WP2-F B; extra accounts are new evidence | P4: identity = account + repo |
| P3-RI3 | NovaArena; registry line 25 | README title is Sakura Walk and says it uses no NovaArena code, assets or scenes; its Android workflow builds Sakura Walk. The registry describes it only as a Godot game | NovaArena work could be done in the wrong codebase | M | Confirmed; where NovaArena itself lives not verified | New | Owner says where NovaArena is and what this repo should be called in the registry |
| P3-RI4 | video-engine; wrangler.jsonc 12 | Its README says the control-center Worker starts workflows there, but VIDEO_REPO is control-center on dev and main. Removed record engine-multi-repo said the owner would delete it (P2-PS14). Not registered | Engine edits made there may have no effect | M | Confirmed in config; deployed value not verified | Extension of C15, P2-PS14 | Owner decides: finish the split or mark it unused |
| P3-RI5 | cartoon-assets, cover-stock; account-tools.ts 156, 180 | cartoon-assets main holds only README while dev is 29 ahead; cover-stock main lacks 10 dev commits. gh_tree and gh_read use the default branch when no ref is given | An agent sees an empty or old repo and may redo work | M | Confirmed | New | State the working branch per repo in the registry |
| P3-RI6 | lockdot, e_commerce_website, ultimate_engine-, english_short_video_maker, auto-click-app, my_music_player, reminder_app | README or build settings use another product name (DevicePulse, RIHAM Store, Shadow-Grid, WordClip Studio, StepFlow, MyPlayer, RemindMe); only reminder_app's registry role states it | A request by app name may not find its repo | M | Confirmed | New | Add aliases when the registry is redesigned |
| P3-RI7 | gh_* and repo_* tools | gh_repos asks for owned repos only; repo_git and repo_read reach only MAIN repos | Extra-account history and branches cannot be listed; collaborator or organization repos would be missed | L | Confirmed from code and tool descriptions | Extension of C1, C15 | P4 |
| P3-RI8 | account-tools.ts 117 | gh_repos prints updated_at, not the last push: control-center shows 12-19 (pushed 12-31), cover-stock 11-26 (pushed 12-30) | Activity can be badly misjudged | L | Confirmed | New | Show pushed_at |
| P3-RI9 | registry/repos.json 24 | cover-stock check says tests in tests/; dev has test/ | A check command could miss the tests | L | Confirmed | New | Fix at the next approved registry edit |

### P3 limitations and not verified
For extra accounts: head hashes, commit history, other branches beyond the dev checks above. Private repo descriptions. Full content equality of the duplicate pairs. Collaborator and organization repos. Where NovaArena's own code is. Live deployments, Cloudflare and Render settings, the deployed Worker's VIDEO_REPO, workflow runs, builds, APKs. Private repo content beyond file lists, branch facts and README openings. Classes marked Unknown need the owner.

## Owner decisions after P3 (2026-12-31): owner-confirmed
These are decisions from the owner, not technical findings. Nothing was re-inspected in the repositories for them. MAIN = hmsojibol999-commits.

| ID | Subject | Owner decision | Relates to | Still not verified or open |
|---|---|---|---|---|
| OD1 | Syrvexa | MAIN Syrvexa-Core is authoritative. GH_TOKEN_2/SYRVEXA is a duplicate, not authoritative; keep it, do not delete or modify it | P3-RI1 | Full equality of the two copies; live Render setting. Syrvexa-Core is not in the registry (not changed here) |
| OD2 | Movie bot | MAIN Syrvexa-Movie-series-Downloader-Bot is authoritative. GH_TOKEN_2/Movie-series-bot is a duplicate, not authoritative; keep it, do not delete or modify it | P3-RI1 | Content equality of the two copies |
| OD3 | NovaArena | An incomplete game project; do not class it as completed. Do not assume the Sakura Walk README represents the actual NovaArena game | P3-RI3; replaces the class 'Sample' for planning | Where NovaArena's own code is; the registry wording. The README mismatch stays an open finding |
| OD4 | video-engine | Status: Unused. Do not delete, modify or merge it, and do not start a repository split; keep it for a possible later decision | P3-RI4, P2-PS14; replaces the class 'Unknown' for planning | Deployed VIDEO_REPO value |
| OD5 | Account profiles | The configured token profiles are different GitHub accounts, not all tokens of MAIN. Repos of GH_TOKEN_2..5 do not belong to MAIN | P3 account overview, P3-RI2 | Extra-account commit history and head hashes |

P4 design inputs: OD1 to OD5. At the time of recording, P4 was not authorized or started.

## P4: multi-repository isolation investigation (2026-12-31)
Read at dev f9efcae, claude-state 39fe7b3. Method: source reading, then the real project, account and repo tool code bundled locally and run against an in-memory fake GitHub (no network call to GitHub, no repository code change). Baseline on the same commit: typecheck and build pass, tests 188/188. 'Reproduced' means the code sends or performs it; whether live GitHub accepts it depends on token permissions (not verified). Design: P4_ISOLATION_DESIGN.md.

Severity: H5, M5, L1.

| ID | Where | Finding | Sev | Status | Slice |
|---|---|---|---|---|---|
| P4-IS1 | project-tools autoLog | A gh_commit to another repo was logged into the unrelated active project | H | Reproduced | S2 |
| P4-IS2 | project_resume, project_checkpoint | Resume of B moved the shared pointer; a checkpoint meant for A, without name, landed in B | H | Reproduced | S2 |
| P4-IS3 | account-tools accountEnv, gh_commit | With another account, a commit to the default branch of SYRVEXA was sent with no guard | H | Reproduced on fake | S1 |
| P4-IS4 | account-tools assertBranchWritable | gh_commit writes main of MAIN repos other than control-center; repo_commit refuses main | M | Reproduced on fake | S1 |
| P4-IS5 | repo_git, repo_commit | delete_branch claude-state and a direct overwrite of a state file were both accepted | H | Reproduced on fake | S1 |
| P4-IS6 | project-tools pushLog, project_checkpoint | Decisions cut to 30 and log to 40, oldest dropped, reply does not say so. creative-engine-upgrade is at 40 log entries. Old state stays in git history | M | Reproduced | S5, P5 |
| P4-IS7 | project-tools mutate, autoLog | 10 parallel events: 3 saved in the test, the rest lost with no message | M | Reproduced (timing simulated) | S5 |
| P4-IS8 | project-tools State | No repository field; last_sha and the REPO section always use control-center | M | Confirmed from code | S3 |
| P4-IS9 | autoLog callers | Commit messages and command first lines of private repos are written to the public state branch | M | Confirmed from code | S2, S7 |
| P4-IS10 | run_command, command_result | A job id is not stored with its repo; the caller must repeat the repo | L | Confirmed from code | P8 |
| P4-IS11 | .github/workflows/claude-exec.yml | The 'Run command' step gets a token with contents: write, so the command itself can push; the main refusal covers only the later commit step | H | Confirmed from the workflow file; not executed | S6 |
