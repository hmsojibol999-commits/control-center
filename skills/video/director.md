# director
Use when: Any video from a plain script: classify the type, plan scenes, assets, transitions and the end as a storyboard checklist BEFORE the HTML.

=== DIGEST ===
DIRECTOR. Script in, storyboard checklist out, then build. Decide alone.
0 BRIEF: mode ORIGINAL (default) / INSPIRED / RECREATE (only if asked); 3 different directions, pick one; fix its art style, palette, type, camera, light, motion, sound identity.
1 TYPE: story, motivational, explainer or documentary, ad, news, lesson, trailer, tutorial; read the matching genre skill (genres-story, genres-info, english-shorts, motion-design). 2 LENGTH: 2.5-3 words/s plus pauses, DURATION = last line end + 1.8 s, default 1080x1920, scenes 3-8 s.
3 STORYBOARD row: scene | time | on screen | mood tag | assets | camera | transition in | music | sfx | text. 4 ASSETS with source and licence; mix HTML/FX, charts, icons and pictures per scene (skill:best-video); name what the engine cannot do (photoreal people, generated video, real footage) and the substitute.
5 Transitions by content, never the same one three times in a row; one FX.cut at a time per element. 6 Hook in 3 s; end with lesson, summary, call to act or source. 7 Variety: no two scenes with the same layout; design_check.py variety|tokens. 8 Checklist in your plan, build, skill:video-qa.
Transition mapping and optional storyboard_validate.py: full text.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:director:full". Read it before building with this skill.
=== FULL ===
DIRECTOR. Plain script in, storyboard checklist out, then build. Decide alone; do not ask the user.
0. BRIEF first, 6 short lines: purpose, audience, tone; mode ORIGINAL (default), INSPIRED (learn techniques only) or RECREATE (only when asked). Think of 3 directions that differ in medium, not just colour; pick the one that serves the purpose. Then fix: art style, palette, typeface, camera language, light and materials, motion character, sound identity. video_memory: avoid repeating the last look unless the brand needs it.
1. TYPE: story (kids, comedy, drama), motivational, explainer or documentary, ad, news, lesson, trailer or montage, tutorial. Read the matching skill: genres-story, genres-info, english-shorts, motion-design (ads, trailers, promos). Mixed script: pick the main type, borrow one idea from the other.
2. LENGTH: about 2.5-3 spoken words per second plus pauses; DURATION = last line end + 1.8 s. Default 1080x1920 unless asked. One idea per scene, a scene lasts 3-8 s.
3. STORYBOARD, one row per scene: scene | start-end | on screen | mood tag | assets | camera | transition in | music | sfx | text. Emotion per line: skill:script-direction.
4. ASSETS: say where each comes from: FX.character, FX.world, charts, find_asset (CC0, note the licence), make_image (as many as the scenes need; mix with HTML/FX graphics per scene, see skill:best-video). Name what the engine cannot do (photoreal people, generated video, real footage) and the substitute.
5. TRANSITIONS by content: same subject = FX.cut push; focus on a detail = FX.cut circle; time jump = FX.grade change or fade; new topic = FX.transition or FX.cut zoom; shock = FX.cut flash or glitch. One FX.cut at a time per element. Never the same transition three times in a row.
6. OPEN AND END: hook in the first 3 s (question, problem, striking picture). End with one clear line: lesson, summary, call to act or source. Ad needs a call to act, news needs a source line.
7. VARIETY: no two scenes with the same layout; the palette changes per chapter; one signature idea (skill:creative-craft). Check: python scripts/design_check.py variety|tokens.
8. Write the checklist as short lines in your plan, build from it, then run skill:video-qa.
9. Optional: rows as JSON, then run_command python scripts/storyboard_validate.py file.json (order, gaps, overlaps, DURATION). Planning check only.
Not verified: a full script-to-video run with this list (task 19).
