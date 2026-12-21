# english-shorts
Use when: English-learning short (1080x1920, about 55 s, one mistake per episode): scene order, colours, text sizes, voice timing, sounds.

=== DIGEST ===
ENGLISH SHORTS. Reference: examples/en-short-ep01-discuss-about.html (job c4de836d387b4782ab2b5ca149bacf0a). Copy the method, change colours, backgrounds, layout per episode.
FORMAT: 1080x1920, about 54 s, 15 lines, 7 scenes: hook (STOP, wrong sentence bubble), the mistake, the correction (light paper, CORRECT badge), the other way, quiz, answer, follow outro.
Render: chatterbox, rate -5, music_volume 0.2, pause 2.3 before the answer, 1.4 before the outro, DURATION = last line end + 1.8.
Colours: ink, paper, red = mistake, green = correct, amber labels, blue second highlight. Fonts Space Grotesk + Inter. Exact hex, text sizes and sounds: full text.
Line styles and cues: skill:voice-direction, skill:sound-direction (start styles are in the full text).
TIMING: scene starts = voice line starts; each word at its VOICE word time, never guessed. People: skill:characters. One FX.canvas background per scene.
Not verified: a full remake with characters.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:english-shorts:full". Read it before building with this skill.
=== FULL ===
ENGLISH SHORTS. Reference: examples/en-short-ep01-discuss-about.html (v1, job c4de836d387b4782ab2b5ca149bacf0a). Copy the method, not the look: change colours, backgrounds and layout per episode.
FORMAT: 1080x1920, about 54 s, 15 voice lines, 7 scenes: 1 hook (big STOP, wrong sentence in a bubble, warning chip), 2 the mistake (example sentence, INCORRECT stamp), 3 the correction (light paper background, CORRECT badge, green card, rule board with pills), 4 the other way, 5 quiz (option A, option B), 6 answer, 7 follow outro. Render: chatterbox, rate -5, music_volume 0.2, pause 2.3 before the answer line (countdown), 1.4 before the outro, DURATION = last line end + 1.8.
COLOURS used: ink #0d0f14, paper #f3efe6, red #ff4d5e = mistake, green #2fe08a / #0f9d58 = correct, amber #ffc23d = small labels, blue #4c8dff = second highlight. Fonts: Space Grotesk for headings, Inter for body.
TEXT SIZES used (px): STOP 280 weight 900; hook bubble words 170; example sentence 80; correct card 96; pills 80; labels 54-68 with letter-spacing 6-12; chip 58.
TIMING: scene starts = voice line starts. Every word appears at its own VOICE word time (find the word in the line by text; fallback: line start + 0.3 s per word): 0.3 s, back ease, rise 40 px, scale .9 to 1. Never guess seconds.
SOUNDS used in Ep01: whoosh, whoosh_fast, slide, swoosh_up, pop, riser (0.45 s before STOP), impact, wrong, strike, highlight; volumes 0.14-0.4.
VOICE AND SOUND per line: skill:voice-direction and skill:sound-direction. Start: hook hook, mistake serious, correction happy:0.8, quiz teach, answer excited, outro cta (not verified by ear).
BACKGROUNDS: one FX.canvas per scene (aurora, grid, paper, bokeh); the correction scene is light on purpose.
PEOPLE: use skill:characters (SVG people and speech bubbles) instead of the old square AI picture.
Check: preview 6 frames per scene change, look at clipped text and bubbles. Not verified: a full remake with characters (project english-shorts-style-upgrade).
