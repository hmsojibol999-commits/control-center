# reference-breakdown
Use when: User gives a reference video: analyze it first. Copy it only if asked (skill:reference-build); else learn its techniques.

=== DIGEST ===
REFERENCE BREAKDOWN. Analyze before writing. An uploaded file is in the chat sandbox, not on the render runner: use ffmpeg there.
1 ffprobe (duration, size, ratio, fps). 2 Frames: 1 fps contact sheets with timestamps (all), 4-8 fps strips at every change; scene detection misses soft transitions. 3 Sound: loudness, spectrogram, onsets, tempo (estimate, unsure); you cannot hear it; words only if transcribed.
4 Shot table per shot: in/out, on screen, positions %, hex colours, type, motion, camera, transitions, sound. 5 Global rules: palette, fonts, margins, cut rate, arc. 6 Why it works: 3 lines.
Long reference: analyze all, agree the build length. Mark every guess. Copy only if asked (skill:reference-build); else INSPIRED.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:reference-breakdown:full". Read it before building with this skill.
=== FULL ===
REFERENCE BREAKDOWN. Analyze before writing anything. An uploaded file is in your chat code sandbox, not on the render runner: use ffmpeg there.
1. ffprobe: duration, size, ratio, fps.
2. Look at frames: 1 frame per second contact sheets with timestamps (all of them), then 4-8 fps strips around every change. Scene detection misses soft transitions, so trust your eyes.
3. Sound: loudness, spectrogram, onset times, tempo (an estimate; mark unsure). You cannot hear it: say what is measured and what is guessed. Speech words only if a tool transcribed them, else ask the user.
4. Shot table, one row per shot: in and out time; what is on screen; positions as percent of frame; colors as hex sampled from frames; type (class, weight, size as percent of height, case); motion (what moves, direction, distance, easing seen in dense frames); camera; transition in and out; sound event.
5. Global rules: palette, fonts, margins, cut rate, motion character, recurring details (grain, labels, shadows), story arc (hook, build, pause, payoff).
6. Why it works: 3 lines. These are what must survive.
Long reference: analyze all of it, but agree on the length to build with the user. Mark every guess. RECREATE asked: skill:reference-build. Otherwise keep only the techniques (INSPIRED) and design anew.
