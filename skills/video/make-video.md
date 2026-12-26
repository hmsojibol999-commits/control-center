# make-video
Use when: One-command flow: plain script to finished video. Ordered stages, progress lines, QC, retry limit 2. Uses render_html only.

=== DIGEST ===
MAKE-VIDEO. Script or base idea in, video out (no script: write it). STEP 0, always and without asking: read skill:best-video:full and the skills it names; the user never names them. Stages in order (before stage 1: the intake of best-video 7; after it no questions), one line per stage: [1/8 understand] done: ...
1 UNDERSTAND (language, type, mood, length) 2 PLAN (skill:director) 3 ASSETS with source, licence, fallback; mix HTML/FX, charts, icons and pictures per scene; no photoreal people or generated video 4 VOICE per-line emotion 5 BUILD one HTML, commit to dev at once 6 PREVIEW (width 1080 height 1920; read motion and layout scans) 7 RENDER draft first, final only when clean; 2-3 min or more: start once, give job_id, no polling 8 QC analyze_media with full 32-hex job_id and the script.
RETRY: fix the cause, rerun that stage only; max 2 retries per stage, then stop and report what failed, what was tried, what is left. Never loop.
FALLBACK: say it in one line, use nearest (1080x1920, 30 fps, edge voice). Never claim a result no tool measured. Checkpoint after stages 5 and 7.
Script paths (storyboard_validate, asset_manifest, design_check, script_check): full text.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:make-video:full". Read it before building with this skill.
=== FULL ===
MAKE-VIDEO. User gives a script or only a base idea (then write the script). Run the stages in order (before stage 1: the intake of best-video 7; after it no questions), print one line per stage: [1/8 understand] done: ...
0. FIRST, before any stage and without asking the user: read skill:best-video:full and every skill it names. The user never has to name skills.
1. UNDERSTAND: language (Bangla = edge voice), type, mood arc, length. Skills: director, script-direction.
2. PLAN: storyboard rows (skill:director). Check the spec: python scripts/storyboard_validate.py file.json (optional).
3. ASSETS: list each one with source, licence and a fallback. Mix is the default: HTML/FX graphics, charts, icons, pictures (make_image, find_asset) and user clips, together in one video or one scene as each line needs; procedural FX is the fallback if a picture fails. Check: python scripts/asset_manifest.py manifest.json. No photoreal people, no generated video.
4. VOICE: per-line emotion, voices per speaker; words feed captions (FX.words). Bangla and English mixed lines: see video-editing notes.
5. BUILD: one HTML file, in parts: first commit the skeleton (DURATION, seek, one TODO line per scene, storyboard and intake answers as a comment), then one commit per scene (repo_commit), then checkpoint. A new session continues at the first TODO. Palette and safe area: python scripts/design_check.py.
6. PREVIEW: render_html preview:true, width 1080 height 1920. Read the report: motion scan, layout scan (OFF SCREEN, CUT TEXT, outside safe area), placeholder text. Fix, then preview again.
7. RENDER: draft:true first; the final render only when the preview is clean. A render of 2-3 min or more: start once, give the job_id, do not poll.
8. QC: analyze_media with the full 32-hex job_id and the script: words 100 percent, no black, frozen, clipping, jump, long silence. Optional: python scripts/script_check.py script.txt narration.txt.
RETRY: if a stage fails, fix the cause and rerun that stage only. Maximum 2 retries per stage. Then stop and report: what failed, what was tried, what is left. Never loop.
FALLBACK: size, fps or a voice not possible = say so in one line and use the nearest (1080x1920 at 30 fps, edge voice). Never claim a result no tool measured.
Checkpoint after stage 5 and after stage 7. Not verified: the whole flow end to end (task 19).
