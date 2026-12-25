# sound-direction
Use when: Planning music, sound effects and levels for a whole video: what plays where and how loud.

=== DIGEST ===
SOUND DIRECTION. Strict: every effect needs a visible event; adds nothing = leave it out; no clutter; one lead effect at a time; music stays under.
Cue map first (time, event, sfx, volume). One-shots 0.15-0.4; at most 3 sounds at once; short silence before a big hit.
Timing by peak: in window.SFX give peak_at (the engine sets the start); in the sfx list start = event time - lag from 'sound sync' (measured once: swell 1.65 s, whoosh_long 0.49 s, pop 0.02 s, impact 0.01 s).
Not verified by ear: ask the user to listen. Full numbers: full text.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:sound-direction:full". Read it before building with this skill.
=== FULL ===
SOUND DIRECTION (render_html music, music_volume, sfx). General loudness advice: skill:script-sound.
SOUND DIRECTOR (strict): every effect needs a visible event; if it adds nothing, leave it out. No clutter. One lead effect at a time; music stays under the effects. For at cues, after the render read 'sound sync' and set start = event time - lag, so the loudest part lands on the event (measured once: swell 1.65 s, whoosh_long 0.49 s, pop 0.02 s, impact 0.01 s).
ENGINE MIX: voice is set to -16 LUFS; music_volume 0.35 puts music about 10 LU under it, 0.2 about 15 LU under; music and effects duck under speech.
MUSIC: one track per video: happy sad tense epic calm funny romantic, default, none or an https URL.
CUE MAP before building, one row per moment: time, event, sfx, volume. One-shots 0.15-0.4, ambience 0.08-0.2 repeated about every 2.6 s, at most 3 sounds at once, short silence before a big hit.
JOBS: transition = whoosh or slide; word or icon lands = pop; wrong = wrong or strike; right = correct or ding; build-up = riser then impact; feeling = sigh, gasp, sad_sting, heartbeat.
TIMING: time cues from VOICE words. A sound peaks after its start (whoosh peaks 0.18 s in). In window.SFX give {peak_at, name, volume} = the moment it must be loudest; old {at} cues work as before. The render_html sfx list still needs at, so start it that much early there.
SOUND DESIGN PLAN, before the cues: identity; music; silence [[from, to]]; events, each with what is seen, sfx, peak_at or at, layer lead|support|bed, volume 0..1, pan -1..1, fx. pan, pan_to, fade_in, fade_out (s), pitch 0.5..2, reverb 0..1 also work on cues; fx is a note only.
Sound names: list_toolbox. Unknown names are skipped and listed in the render report.
Not verified: the mix by ear.
