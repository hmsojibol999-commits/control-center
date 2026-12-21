# video-workflow
Use when: Steps from brief to delivery: preview, final render, render times, analyze_media before delivering.

=== DIGEST ===
VIDEO WORKFLOW (render_html). 1 Read list_toolbox once; 4-line brief (mood, colors, fonts, layout, motion). Story or feeling: skill:script-direction, then skill:emotion-craft and a genre skill.
2 Voice drives timing: VOICE word times, never guessed seconds.
3 Preview: preview:true, preview_times 6 or fewer; check_render (contact sheet + motion strip); fix clipped text, overlap, look-alike frames. draft:true = quick 30 fps, never final.
4 Final: preview:false. Seen times (guide only): about 115 s for a 6 s voice video with cached lines, 250-290 s with a new line, about 540 s for 17 s 1080p. Render of 2-3 min or more: start once, no polling, give the job_id.
5 Before delivering: analyze_media with the full 32-char job_id; report only what it measured; UNSURE stays unsure.
Limits: page 500 KB max; no internet in the page; html_path read from branch ref; engine_ref default main. English voice edge or chatterbox, other languages edge only; music:'none' turns music off.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:video-workflow:full". Read it before building with this skill.
=== FULL ===
VIDEO WORKFLOW (render_html).
1. Read list_toolbox once. Write a 4-line brief: mood, colors, fonts, layout and motion.
1b. Story, people or feeling: read skill:script-direction first (per-line table: emotion, pace, pause, face, music, camera, sfx, colour), then skill:emotion-craft for the peak line and a genre skill (genres-story, genres-info, english-shorts). Build the HTML from the table.
2. Voice drives timing: use VOICE word times for every animation and sound, never guessed seconds.
3. Preview: render_html with preview:true and preview_times (6 or fewer). check_render shows a contact sheet and a motion strip. Fix clipped text, overlap, frames that look alike. draft:true is a quick 30 fps check, never the final.
4. Final render: preview:false. Times seen in tests (one run each, so only a guide): about 115 s for a 6 s voice video when its lines are cached, 250-290 s with a new line, about 540 s for a 17 s 1080p video. For a render of 2-3 minutes or more: start render_html once, do not poll in a loop, give the user the job_id.
5. Before delivering any audio or video: run analyze_media with the full 32-character job_id. Report only what it measured. An UNSURE stays unsure. Fix real faults and render again.
Limits: page max 500 KB; no internet in the page (use assets, make_image, find_asset); html_path is read from branch ref; engine_ref picks the render engine (default main); edits patches the file in memory without saving it.
Voices: English can use edge or chatterbox (natural, slower); other languages always use edge. music is on by default; music:'none' turns it off.
