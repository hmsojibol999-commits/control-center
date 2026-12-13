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

seek-pure-animation, video-workflow, bangla-video, video-qa, creative-craft.

## Known overlap (honest note)

`toolbox-doc.ts` already holds the hard rules and the design brief. The skills add the failure patterns, the render flow with measured times, Bangla specifics, and a QA checklist. If the measurement shows no gain for one of them, remove it.
