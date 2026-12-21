# video-qa
Use when: Judging a preview or finished video: frame checklist and how far to trust analyze_media.

=== DIGEST ===
VIDEO QA. Look: contact-sheet frames not alike; motion strip without overlap, clipped text or jumps; headline 64 px or more on 1080 wide, 2 lines at most; 80 px safe margin; captions lower third.
Rules: every visible word is spoken at that moment; every motion has FX.sfx at its start; all timing from VOICE words.
Emotion: peak line has voice, face, look, music, camera from one tag; at most one peak per 10 s; music about 0.2; slow-mo moves scene time only. analyze_media cannot judge feeling: look at frames.
Sound (full 32-char job_id): script match, loudness (seen -15 to -16 LUFS, peak -1.6 to -2.4 dB), speed, pauses, faults. Static text video = 'picture does not change' (expected).
Trust: words over music or noise are UNSURE; music and laughter detection weak. Say unsure when unsure.
Fix one cause at a time, re-preview, then render. Never call it good without frames and report.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:video-qa:full". Read it before building with this skill.
=== FULL ===
VIDEO QA (after the preview and after the final render).
Look: contact-sheet frames must not look alike (colors, layout); the motion strip shows no overlap, clipped text or jumps; headline 64 px or more on a 1080 px wide video and 2 lines at most; 80 px safe margin; captions in the lower third, not over key content.
Rules: every visible word is spoken at that moment; every motion has its own FX.sfx at its start; all timing comes from VOICE words.
Emotion check (videos with feeling): each peak line has voice emotion, face, look, music and camera set from the same tag (skill:emotion-craft); calm lines around it; at most one peak per 10 s; music about 0.2 under voice; slow-mo moves scene time only (voice and captions keep real t). analyze_media gives pitch range and pace per line (little pitch change = flat), but it cannot judge feeling: say so and look at the frames.
Sound (analyze_media with the full 32-character job_id): script match (every script word heard); loudness and peak (seen in two tests: about -15 to -16 LUFS, true peak about -1.6 to -2.4 dB); speech speed and pauses; the faults list. A static-text video is reported as 'picture does not change': expected.
Trust: words heard over music, applause or noise are marked UNSURE (Whisper can invent words there). Music detection was not proven live. Laughter detection is weak: do not rely on it. When the tool says unsure, say unsure.
Fix loop: change one cause at a time, re-preview, then render. Do not call a video good without looking at the frames and reading the report.
