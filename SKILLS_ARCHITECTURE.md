# SKILLS_ARCHITECTURE

Project `skills-addition` (2026-12-13). Skills live inside the MCP (not in the Claude app) because the user switches accounts and the MCP is the same on every account.

## What a skill is here

A short English note (2000 chars max) on something Claude cannot know alone about THIS engine. Never a template, never a general coding lesson. Creative freedom stays: skills are helpers.

## How it works

- `cloudflare/skills.ts`: `SKILLS` = { name: { when (1 line), body } } and `skillsText(topic)`.
- `list_toolbox({topic:'skills'})` returns the index (one line per skill). `list_toolbox({topic:'skill:<name>'})` returns one body.
- The core doc (`toolbox-doc.ts`) has ONE pointer line. Skills are read only when they fit the task, so they cost nothing when unused.
- Tool text growth is one small phrase in the `topic` description (`budget.test.ts` guards it).

## Rules for a new skill

1. Only what Claude cannot know alone (our engine, our flow, Bangla, our QA). No duplicates of general knowledge.
2. Written from verified repo docs. Outside sources: ideas only, check the license first, copy nothing unverified.
3. One entry in `SKILLS` with the exact layout (the test reads it); update `SKILL_COUNT` in `src/__tests__/skills.test.ts` on purpose.
4. Measure with and without the skill; drop it if it does not help.

## Current skills

seek-pure-animation, video-workflow, bangla-video, video-qa, creative-craft, plus the later packs (see list_toolbox topic skills).

Added 2026-12-18 (ideas from uploaded Apache-2.0 plugin zips, rewritten for this engine, nothing copied): multi-format, thumbnail-cover, accessible-video, brand-kit, series-plan. Skipped on purpose: NVIDIA/Zoom/finance/sales/legal skills (not for a free video engine); three identical knowledge-work zips counted once.

## Types (2026-12-19)

Each skill has a type: `core` (think-first, agent-efficiency, weak-points-guard, debug-verify, mcp-tools; every project) or `video` (the rest). `skillType(name)` in `skills.ts` decides. `list_toolbox topic skills` shows core and a count of the other types; `skills:video` lists that type; `skill:<name>` still reads any skill. `project_resume` prints only the core names. `registry/repos.json` says which types each repo uses. App skills are files `skills/app/*.md`; a game folder is added with the first game skill.

## Skills as files (task 15, 2026-12-21)

All 41 built-in skills are exported to `skills/core/` (5) and `skills/video/` (36) by `scripts/export-skills.mjs` (lossless: it re-reads each file and compares; existing files are kept, `--force` overwrites). File layout: `# name`, `Use when: ...`, then `=== DIGEST ===` (long skills only) and `=== FULL ===`. `list_toolbox topic skill:<name>` now reads the FILE first (digest, else whole text; `:full` = full section) and falls back to `skills.ts` if the file is missing or GitHub fails. So a skill can be edited from the phone with no redeploy. The index (`skills`, `skills:<type>`) still comes from `skills.ts` until the built-in copy is removed on purpose.

Not done on purpose: the built-in copy in `skills.ts` and `skill-digests.ts` is kept as the fallback (and its tests). A phone edit changes the file only, so the built-in copy can become older than the file: the file is the truth. Remove the built-in copy only after Sajib says so.

## Known overlap (honest note)

`toolbox-doc.ts` already holds the hard rules and the design brief. The skills add the failure patterns, the render flow with measured times, Bangla specifics, and a QA checklist. If the measurement shows no gain for one of them, remove it.
