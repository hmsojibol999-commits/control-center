# sound-direction
Use when: Planning music, sound effects and levels for a whole video: what plays where and how loud.

=== DIGEST ===
SOUND DIRECTION: sound is your job. List every element and voice line, decide sound or silence for each (unsure = silence); every effect needs a visible event; no clutter; one lead at a time; music under.
One event list drives animation and peak_at. Hits go in voice pauses. Fix every sound gate warning.
Cue map first (time, event, sfx, volume). One-shots 0.15-0.4; at most 3 sounds at once; short silence before a big hit.
Timing by peak: in window.SFX give peak_at (the engine sets the start); in the sfx list start = event time - lag from 'sound sync' (measured once: swell 1.65 s, whoosh_long 0.49 s, pop 0.02 s, impact 0.01 s).
Not verified by ear: ask the user to listen. Full numbers: full text.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:sound-direction:full". Read it before building with this skill.
=== FULL ===
SOUND IS YOUR JOB: the user places no sounds. You decide where, which, when, how loud, and where to stay silent.
1 LIST every element after the script (enter, leave, slide and from which side, transition, hit, count, change) and every voice line.
2 DECIDE each. SOUND: scene change, the key reveal, a real contact, a big or fast motion, the place (quiet ambience). SILENT: small or repeated items (only the first of a group), slow drifts, captions, important words, feeling lines, and when unsure. Short silence before a big hit.
3 PICK: small UI = tick, click, pop; slide or transition = whoosh sized to the move (pan from its side, pan_to where it goes); landing = impact; one cinematic hit at most; build = riser or swell ending on the reveal; wrong = strike; right = ding; feeling = sigh, gasp, sad_sting, heartbeat. One sound family per video. Prefer rec_*, kenney_ui_* and a rec_ music bed.
4 TIME: one event list in the page drives animation and peak_at (motion: fastest point; landing: contact frame). Old {at} cues and the sfx list: start = event time - lag from 'sound sync'.
5 VOICE FIRST: hits go in pauses (VOICE word times); on speech only soft support (under 0.3).
6 LEVELS: one-shots 0.15-0.4, ambience 0.08-0.2; at most 3 at once, one lead. music_volume 0.35 = about 10 LU under voice; music and effects duck under speech.
7 CHECK: fix every sound gate warning (early start, long ring, crowding, hit on speech). Say the mix is not ear-checked.
SHEET (required): window.SHEET = [{t, what, sfx: name or null, why}], one row per element from step 1; a silent row says why; every cue except ambience has a row at its moment. A mismatch stops the render.
NO WASTED RENDERS: build page, SHEET and cues from one event list; run preview:true first; fix every gate fail and warning in ONE round; full render only after sound gate: PASS.
FIELDS: window.SFX {peak_at, name, volume, pan, pan_to, fade_in, fade_out, pitch 0.5..2, reverb 0..1, bus atmosphere|foley|ui|impacts}. Music moods: happy sad tense epic calm funny romantic, default, none or https URL. Names: list_toolbox.
