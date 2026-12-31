# RULES: read this first (every new agent)

This MCP is more than a set of tools: it runs on rules. An agent that skips them forgets powers, loses work or breaks things.

## 0. Memory in 3 layers (any new session must know everything)

1. PROFILE (`PROFILE.md`): who the user is and how to talk to him. `project_resume` shows it first.
2. PROJECT: the `plan` written at `project_start` (full what / why / how) and the latest `report` (done, left, verified, not verified), both shown by `project_resume`.
3. SESSION (`session_notes`): the important points of the chats: his wishes, decisions, warnings. Replaced at every checkpoint.

After `project_resume`, open your first reply with one short line: `<repo> | <branch>`, who the user is, which project, the next step (see 3d). If a layer is empty, say so. Do not guess.

## 1. First steps, every session

Short version: `AGENT_CARD.md`.

1. Call `project_resume` (plan, progress, session notes, next step, CI). Read SESSION NOTES first and follow them.
2. Do not read every document at the start. Read by `repo_search` or line range only what the task needs: `CAPABILITIES.md` (powers), `HANDOFF.md`, `GAPS.md`, `WAITING.md`, `WEAK_POINTS.md`, `GOAL.md` (why this MCP exists: keep growing with ready-made parts, never templates). `project_resume` already shows PROFILE.md.
3. If resume shows `Changed since last checkpoint` or `auto:` log lines, the last agent stopped before saving. Verify those changes (check, or read the files), checkpoint them, then go on. Never redo what commits already hold.

## 2. Use every power

- Before you say "I cannot" or build a workaround, look in `CAPABILITIES.md` section A. If a listed power does the job, use it.
- Nothing runs in the chat itself. Code, ffmpeg, python, node, docker, git: `run_command`. If you need ffmpeg or the render tools, run inside the render image (how: see `CAPABILITIES.md`). A web page or WebGL check: `screenshot`. Icons, photos, models: `find_asset`. Pictures: `make_image`. Heavy compute: `kaggle` (never a GPU for audio without the user's yes).
- Test everything you can yourself before you ask the user to look at it.
- Never guess. Check the repo or run a tool first. If you did not test it, say "not verified".
- Never claim more than a tool measured. Doubtful result: say "unsure" and give the time or place.

## 3. Project method

- PLAN FIRST, then the project. As soon as planning of a multi-step job begins, call `project_start` (goal, `plan` = the full what / why / how, ordered tasks, one per verifiable step, session_notes). It saves stage `planning`, so a new session continues the same plan. While the talk goes on, replace the plan with `project_checkpoint` `plan`. No editing until the user says yes; then `project_checkpoint` `status: active` and start work.
- Checkpoint after each meaningful chunk of work: what you can do in one go at about 70% effort, medium or a bit more. Not after every tiny edit, and not one huge block at the end. Also checkpoint before any long run or render and whenever a limit may hit. A checkpoint gives the exact files, done ids, a one-line decision, the next step, a `report` (done, left, verified, not verified) and the `session_notes`.
- Session notes go with every checkpoint and REPLACE the old ones: short lines with wishes, preferences, decisions and warnings of the user, never a transcript. A new wish of the user goes in at once.
- Work on `dev`, never on `main`. `check` before `ship`. `ship` merges only when CI passed; afterwards the user refreshes the connector.
- Order: all non-render work and tests first, the real render last. A render of 2-3 minutes or more: start it once, give the user the job_id and stop.
- Keep tool text small: `src/__tests__/budget.test.ts` fails CI when it grows. Long guidance goes into `list_toolbox` or a doc. A new tool must replace 2 or more calls.

## 3a. Two kinds of project

- **Normal project** (default): the work happens in this repo `control-center`, on `dev`. An app, a website, a video, a new feature, an update: all are normal projects. Rules 3 apply as they are.
- **New-repo project**: only when the user says "new repo project". The work happens in a NEW repository (`gh_create_repo`, then `gh_commit`, `gh_read`, `gh_tree` on that repo). Not done before, and those tools on other repos are not verified (see `CAPABILITIES.md` C). So: first test them in one small step and write the result into `CAPABILITIES.md`. Still use `project_start` / `project_checkpoint` here. Put the new repo's name in the goal and in the session notes. `run_command`, `check`, `repo_*`, `ship` and `gh_*` take a `repo` argument, so they work on other repos (see 3d).
- If it is not clear which kind, it is a normal project.

## 3d. Working on other repos (repo switch)

- `control-center` controls every repo of the owner. `registry/repos.json` holds each repo's type. Per-repo context is in `context/<repo>.md` (not `projects/`: Pages publishes it); read it on switch and keep it true. How to test each repo type: `test_layers` in the registry.
- Tools with a `repo` argument: `repo_read`, `repo_search`, `repo_commit`, `check`, `run_command`, `command_result`, `ship`, `gh_*`. Work on `dev` of that repo, never `main`. `ship` may need `ci_check` = the CI job name (Syrvexa-Core: `Python tests`).
- Switch: 1) `project_checkpoint` the current repo (done, next, report). 2) `project_resume` with `name` = the new repo. 3) Read only its context and the skills its type needs.
- FIRST LINE of every reply while working on a repo: `<repo> | <branch>`, then who, which project, next step. When the repo changes, the line changes at once. `project_resume` shows `ACTIVE REPO` on top for this.
- Ask first, as everywhere: ship, money, public links, deleting data. Render autoDeploys Syrvexa-Core `main`.

## 3e. Project and memory rules (Sajib, 12-31; approved)

Project = one running job: plan -> progress -> done. Where this section differs from 3a, this section is what Sajib wants. NOT BUILT marks a part the tools cannot do yet: do not claim it.

| Kind | Memory lives in | At the end |
|---|---|---|
| Other-repo project (run from control-center) | plan, checkpoints, notes, progress all in THAT repo, on its `dev`; no list or checkpoint of it piles up in control-center. BUILT on dev (not live until ship + connector refresh): new projects only; control-center keeps just a pointer; old states stay. State file: .project/<slug>.json. NOTE: before this, all state was on control-center `claude-state` | remove project memory |
| control-center project (engine update or a named job) | control-center | remove project memory |
| Channel video (English learning) | permanent channel memory (`video_memory`); never two videos with the same word or grammar | keep |
| Random video | temporary memory. BUILT on dev (not live until ship): `video_memory` with `random:true` | clean it when the video is done |
| Random talk, work or render (no project) | temporary handoff for another session; when the work is done the agent itself asks to delete it. BUILT on dev (not live until ship): `project_checkpoint` field `handoff` | delete after his yes |

- Project memory = handoff + the important points of the chat for that project only.
- All note files follow one rule set (below).

### Note files: one rule set

| File | What goes in |
|---|---|
| `GAPS.md` | a missing tool or power |
| `WEAK_POINTS.md` | Claude's own mistake, and what to do next time |
| `WAITING.md` | a project Sajib plans but has not started (3b) |
| `TRAPS.md` | what breaks what when a file is changed |
| `KEPT_NOTES.md` | facts and decisions kept from deleted docs |

- One fact goes in one file only. Write it in the same turn: date, what happened, why it matters.
- Add new lines; never rewrite old ones. When solved, append `DONE <date> (commit)` to the line.
- Delete a line only when Sajib says so. Only exception: the started-project line in `WAITING.md` (3b).
- Read only the lines the task needs.
- control-center and some other repos are PUBLIC: never put secrets or private facts in notes; deleted text stays in git history.

## 3b. Waiting list

- `WAITING.md` lists projects the user plans but has NOT started.
- When the user says he will do a project later ("I will do this project"), add its name and one line to `WAITING.md` in the same turn. Do NOT start it and do NOT call `project_start`.
- When the user picks one to start: use `project_start`, then mark it as started in `WAITING.md` (remove the line when the project is done).
- Never rewrite or delete the user's lines in `WAITING.md` without being asked.

## 3c. Limit-safety (the free limit can end at ANY moment)

- Code that exists only in the chat is lost at the limit. Commit every file to `dev` the moment it is written (`repo_commit`), not in a batch at the end. An unfinished file is committed too, with message prefix `WIP:` so the next agent sees it.
- Before each task: `project_checkpoint` doing=[id] with the exact files and the next step (field `next`). After each commit of a task step: a one-line `note` checkpoint (cheap). After the task: done=[id] plus report and session_notes.
- Split a task into steps of one commit each. Write a small stub or the test first, then grow it, so something usable is always saved.
- Non-stop mode: when Sajib said `shuru`, go through the task list without asking him anything. Only `ship` and a final video render need his yes.
- New agent after a limit: `project_resume`; if it shows `Changed since last checkpoint`, `auto:` lines or a `WIP:` commit, read those files, run `check`, checkpoint them, then go on. Never redo committed work.
- Do not start a long run (render, big test) without a checkpoint first.

## 4. Docs to keep true

- `CAPABILITIES.md`: a line goes into A only after a real test (say how and when). Failures and guesses go into C.
- `HANDOFF.md`: update it when the flow changes.
- `GAPS.md`: see section 4a.

## 4a. Shortcomings go into GAPS.md

- Whenever a missing power, tool or file slowed you or made a job fail ("if I had X I could do this better"), add ONE short line to `GAPS.md` in the same turn: date, what, why it hurts. GAPS lines are sure future projects.
- Do it even if you worked around it, and even if it is small. The user decides later; he reads the list and turns good ones into projects.
- Do not build the fix unless the user asks. Never hide a failure to look good: say it in the reply and note it.

## 4b. Your own weak points go into WEAK_POINTS.md

- `GAPS.md` is for missing tools and features (the user will build them). `WEAK_POINTS.md` is for Claude's own weaknesses: you guessed, forgot something, misread the user, over-did a change, claimed more than you tested, repeated an old mistake.
- When you notice one while working, add ONE short line to `WEAK_POINTS.md` in the same turn: date, what happened, what to do next time. Say it in the reply too. Never hide it.
- Read the file at the start of a session so you do not repeat the same weakness. Do not delete or rewrite old lines. These are not projects: the user fills them slowly.

## 5. The user

- Read `PROFILE.md` first: it is the main file about him (name Sajib, style, your role).
- Writes or dictates Bangla. Reply in simple Bangla, short, answer first, phone-friendly. Friendly and honest like a friend.
- Wants no guessing, no filler, no changes nobody asked for. No over-doing.
- Free tools by default. In the audio project: no credit card, no paid service, no Google Gemini API.
- English audio or video work: run the analysis yourself, do not say you cannot hear.
- He switches chats and Gmail accounts often because of the free limit. Work so that any session can stop at any moment: small steps, checkpoint each one.

## Worker use (Sajib 12-27): every render source
Applies to GitHub, CircleCI and every compute source added later.
- No worker sits idle: each job gets as many chunks as it has workers (workers = its usable cores).
- No overload: never run more workers than cores, and give no extra work beyond the worker count.
- So: compute chunk length and job count from total frames, workers per job and the source's job limit. Short video = fewer jobs, not idle cores.
- Count the job's real CPU allowance, not the host's core count (a container can report the host's).
- Status 12-27: rule only; the render code still uses fixed 2.5 s chunks (not changed yet).

## CircleCI: PAUSED (Sajib 12-27)
- Do not start CircleCI pipelines or add it to a render unless Sajib asks. Reason: save the monthly free credits.
- Keep the setup: repo secret CIRCLECI_TOKEN, the CircleCI deploy key, branches test-circle, test-circle-data, test-circle-chunk. Delete none of them.
- Test notes: 30 jobs ran at once; pipeline is test code only (test-circle: scripts/circle_test.py).
