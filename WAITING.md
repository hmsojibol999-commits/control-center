# WAITING (অপেক্ষার নোটবুক)

Projects the user plans but has NOT started. Not tasks, not running. The user picks one from here and says start; only then an agent calls `project_start`.
Rule for agents: when the user says he will do a project, add its name and one line here. Do not start it. Do not delete or rewrite his lines (see RULES.md 3b).

## Waiting

- Kaggle GPU rendering for frames (earlier plan, tasks 7-8). Paused by the user: a GPU probe stayed queued over 20 min on 2026-12-13, speed not measured. Source: HANDOFF.md, CAPABILITIES.md C.
- `later-upload-and-web-testing`: let a file from the user's phone reach the MCP, and test web pages that need voice. Planned earlier. Source: GAPS.md, HANDOFF.md.
- `voice-research`: research Claude's voice (added by the user 2026-12-13; next project, not started). User's intent: we build our own voice ourselves, not depend on others' voice models.
- `skills-addition`: STARTED 2026-12-13 (project skills-addition, project_start done). Remove this line when the project is done. Status 12-16: 10/12; measure (task 11) and docs/ship (12) left.

- `capcut-upgrade`: STARTED 2026-12-14 (project capcut-upgrade, user said yes). Remove this line when shipped and done. Status 12-16: CAPABILITIES A7 and TESTING say tests 19/19; no project state file found; real-phone tests pending.

- `english-shorts-style-upgrade` (added 2026-12-15, user said he will remake later; project_start only saved the plan in stage 'planning', no editing yet). Sajib's feedback on Ep01 (discuss-about): cartoon characters and examples were loved; wants it more advanced and sharper, and wants PEOPLE shown in the examples to be more attractive. Plan: 2 people talking in the rule scene (wrong sentence = red X in one speech bubble, right = green tick in the other), better cutout character images, bigger bolder text, more motion (slide-ins, typing bubbles, pop marks, confetti). Keep: dark ink style, 7 scenes, ~54 s, 1080x1920, music_volume 0.2, chatterbox rate -5. Ep01 v1 final: examples/en-short-ep01-discuss-about.html, job c4de836d387b4782ab2b5ca149bacf0a. Open question: remake Ep01 first, Ep02, or both (Ep01 then Ep02).

- `engine-detail-upgrade` (written 2026-12-15, Sajib will say start/shuru later; plan saved in stage 'planning', NO editing yet). Goal: engine makes more detailed, sharper, character-rich videos. Do it BEFORE the Ep01 remake. Tasks: SVG/Lottie character pack + sharpness test; same-face test for AI images; skills `english-shorts` and `characters`; small gaps (seeded FX.scramble, gl_join 'blocked gsap.js', rembg in image, cartoon asset source); denser frame sheet and motion check; 30 vs 60 fps speed test; update CAPABILITIES/GAPS, check, ship.

- `mcp-gateway` (added 2026-12-16; NEXT after engine-sounds is finished; NOT started). Free Claude allows one custom connector, so DocuVideo calls outside remote MCP servers as a gateway. Idea: 2 tools only (upstream_list, upstream_call), fixed URL allowlist, keys in Cloudflare secrets, long replies trimmed, no OAuth and no local/stdio servers. Order: gateway, Cloudflare Docs test, measure token cost, then Context7, DeepWiki. HyperFrames (Apache 2.0): learn from its code, not as a server. Sajib's wishes: free, open source preferred (Context7 backend and DeepWiki are not fully open), only what runs on GitHub, no Kaggle/GPU, save tokens without losing quality.

- `engine-detail-upgrade` references (added 2026-12-16, user agreed; NOT started). Use: github.com/patch-gg/pixelfx (MIT, see NOTICE.md; copy only needed effects, pixel style); github.com/Vincentwei1021/video-shotcraft (Apache-2.0; ideas for shots and camera moves only, Remotion has its own licence); github.com/lemomo-ai/lemo-opuscar (learn style and directing guides; check licence per part, some non-commercial); librosa (audio checks). Later if needed: ManimCommunity/manim, pmndrs/react-three-rapier (needs React). Skipped: ahujasid/mcp-for-blender. Read from page or search results only (manim, librosa, rapier from memory); source code not read yet.

- `engine-foundation` (added 2026-12-16, user said add; NOT started; from a ChatGPT review, four points checked against dev). 1) Chatterbox fallback/retry in sharded voice stage; 2) write engine commit and HTML ref into the render report; 3) list_toolbox sends small topic parts, not the full 19.5k guide; 4) automatic media check before the release is published. Later: deterministic frame test, persistent job state, private delivery, LICENSE file.

- `engine-final` (added 2026-12-16): ONE merged project that now holds engine-sounds 6-15, engine-foundation, mcp-gateway, engine-detail-upgrade references, english-shorts-style-upgrade (Ep01), and the GAPS/WEAK_POINTS fixes. Plan: FINAL_PLAN.md; project_start done (stage planning). The lines above that it holds are NOT started separately. Waiting for Sajib's start/shuru.
  Status 2026-12-17: started and nearly done (ship and final report left); remove the held lines after ship.

## Note

- Only these two were found in the repo files (checked 2026-12-13). Other projects the user listed elsewhere are not here yet (not verified): he will tell them and an agent adds them.
- Small tool shortcomings stay in `GAPS.md`, not here.
