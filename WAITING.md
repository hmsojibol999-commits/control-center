# WAITING (অপেক্ষার নোটবুক)

Projects the user plans but has NOT started. Not tasks, not running. The user picks one from here and says start; only then an agent calls `project_start`.
Rule for agents: when the user says he will do a project, add its name and one line here. Do not start it. Do not delete or rewrite his lines (see RULES.md 3b).

## Waiting

- Kaggle GPU rendering for frames (earlier plan, tasks 7-8). Paused by the user: a GPU probe stayed queued over 20 min on 2026-12-13, speed not measured. Source: HANDOFF.md, CAPABILITIES.md C.
- `later-upload-and-web-testing`: let a file from the user's phone reach the MCP, and test web pages that need voice. Planned earlier. Source: GAPS.md, HANDOFF.md.
- `voice-research`: research Claude's voice (added by the user 2026-12-13; next project, not started). User's intent: we build our own voice ourselves, not depend on others' voice models.
- `skills-addition`: STARTED 2026-12-13 (project skills-addition, project_start done). Remove this line when the project is done. Status 12-16: 10/12; measure (task 11) and docs/ship (12) left.

- `capcut-upgrade`: STARTED 2026-12-14 (project capcut-upgrade, user said yes). Remove this line when shipped and done. Status 12-16: CAPABILITIES A7 and TESTING say tests 19/19; no project state file found; real-phone tests pending.

- `engine-detail-upgrade` (written 2026-12-15, Sajib will say start/shuru later; plan saved in stage 'planning', NO editing yet). Goal: engine makes more detailed, sharper, character-rich videos. Do it BEFORE the Ep01 remake. Tasks: SVG/Lottie character pack + sharpness test; same-face test for AI images; skills `english-shorts` and `characters`; small gaps (seeded FX.scramble, gl_join 'blocked gsap.js', rembg in image, cartoon asset source); denser frame sheet and motion check; 30 vs 60 fps speed test; update CAPABILITIES/GAPS, check, ship.

- Leftovers from engine-final (shipped 2026-12-17, merge 0d2b906; not started): Ep02; Bangla voice; own-voice training; deterministic frame test; persistent job state; private delivery; LICENSE file.

- `builder-library` (added by Sajib 2026-12-26; his next project, NOT started; start after visual-engine-v2 is complete; see also `engine-detail-upgrade` above, merge overlaps when planning). Goal: give any script, Claude builds rich detailed creative video using the engine's full power. User calls these templates; meaning = parametric builders with many looks, not fixed copies.
  1. Humans: rig, face + expressions, mouth, hands with fingers, clothes, hair, body types; walk/sit/run.
  2. Animals: horse, birds, pets, cattle; rigged.
  3. Nature: tree kinds, plants, grass, flowers, rocks, water, sky/clouds, weather.
  4. Buildings: house styles; door, window, roof, wall variants; old/new/broken.
  5. Roads and places: road, path, bridge, fence, village, city.
  6. Props: bags, furniture, utensils, tools, vehicles.
  7. Story-special objects stay hand-written per video.
  8. Make Claude actually use it: close-up approval of characters/props before the full video; a check that reports unused engine tools and primitive-only figures (today's checks do not judge looks; owl-creek loaded fx-model and never used it).

- `gh-read-binary` (Sajib 12-29, waiting): DocuVideo tool that returns a repo image as base64 (chunked if large) so a session can rebuild it from the saved tool result, no Claude GitHub link needed. Until then Sajib attaches the pictures by hand each session.

## Dropped

- 2026-12-26, Sajib: the Kaggle GPU line and `voice-research` above are dropped. Do not propose or start them.

## Note

- Only these two were found in the repo files (checked 2026-12-13). Other projects the user listed elsewhere are not here yet (not verified): he will tell them and an agent adds them.
- Small tool shortcomings stay in `GAPS.md`, not here.

## Faster render with GitHub Actions (Sajib, 12-27; talk in a NEW session, not started)
- Goal: use the full GitHub Actions power of ONE account (main) to cut render time. Do not lower quality (no removing shadow/particle/texture).
- Do not split renders across the other accounts.
- Ideas to check: equal work per job, small draft, preview first, up to 20 jobs; measure before changing.
- Done 12-27: gh_* tools take `account`; secrets GH_TOKEN_2..5 work (shipped 21c3d43). Test repos mcp-access-test in the extra accounts can be deleted by Sajib.
- CPU test: GitHub runner 4 vCPU, 15.6 GB (scripts/bench_cpu.py on dev). Kaggle run stayed queued.
