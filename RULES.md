# RULES: read this first (every new agent)

This MCP is more than a set of tools: it runs on rules. An agent that skips them forgets powers, loses work or breaks things.

## 1. First steps, every session

1. Call `project_resume` (plan, progress, session notes, next step, CI). Read SESSION NOTES first and follow them.
2. In ONE `repo_read` call (ref dev) read `RULES.md`, `CAPABILITIES.md`, `HANDOFF.md`, `GAPS.md`.
3. If resume shows `Changed since last checkpoint` or `auto:` log lines, the last agent stopped before saving. Verify those changes (check, or read the files), checkpoint them, then go on. Never redo what commits already hold.

## 2. Use every power

- Before you say "I cannot" or build a workaround, look in `CAPABILITIES.md` section A. If a listed power does the job, use it.
- Nothing runs in the chat itself. Code, ffmpeg, python, node, docker, git: `run_command`. If you need ffmpeg or the render tools, run inside the render image (how: see `CAPABILITIES.md`). A web page or WebGL check: `screenshot`. Icons, photos, models: `find_asset`. Pictures: `make_image`. Heavy compute: `kaggle` (never a GPU for audio without the user's yes).
- Test everything you can yourself before you ask the user to look at it.
- Never guess. Check the repo or run a tool first. If you did not test it, say "not verified".
- Never claim more than a tool measured. Doubtful result: say "unsure" and give the time or place.

## 3. Project method

- A multi-step job starts with `project_start` (goal, ordered tasks, one per verifiable step, session_notes). No editing before it exists.
- Before a task: checkpoint it as `doing` (exact files, next step). After it: checkpoint `done` (one-line decision, next step). Never batch checkpoints.
- Session notes go with every checkpoint and REPLACE the old ones: short lines with wishes, preferences, decisions and warnings of the user, never a transcript. A new wish of the user goes in at once.
- Work on `dev`, never on `main`. `check` before `ship`. `ship` merges only when CI passed; afterwards the user refreshes the connector.
- Order: all non-render work and tests first, the real render last. A render of 2-3 minutes or more: start it once, give the user the job_id and stop.
- Keep tool text small: `src/__tests__/budget.test.ts` fails CI when it grows. Long guidance goes into `list_toolbox` or a doc.

## 4. Docs to keep true

- `CAPABILITIES.md`: a line goes into A only after a real test (say how and when). Failures and guesses go into C.
- `HANDOFF.md`: update it when the flow changes.
- `GAPS.md`: a missing tool or feature that slowed you gets one short line (date, what, why it hurts). Do not build it unless the user asks. The user turns these lines into projects.

## 5. The user

- Writes or dictates Bangla. Reply in simple Bangla, short, answer first, phone-friendly.
- Wants no guessing, no filler, no changes nobody asked for.
- Free tools by default. In the audio project: no credit card, no paid service, no Google Gemini API.
- English audio or video work: run the analysis yourself, do not say you cannot hear.
