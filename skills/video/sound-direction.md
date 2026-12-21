# sound-direction
Use when: Planning music, sound effects and levels for a whole video: what plays where and how loud.

=== FULL ===
SOUND DIRECTION (render_html music, music_volume, sfx). General loudness advice: skill:script-sound.
ENGINE MIX: voice is set to -16 LUFS; music_volume 0.35 puts music about 10 LU under it, 0.2 about 15 LU under; music and effects duck under speech.
MUSIC: one track per video: happy sad tense epic calm funny romantic, default, none or an https URL.
CUE MAP before building, one row per moment: time, event, sfx, volume. One-shots 0.15-0.4, ambience 0.08-0.2 repeated about every 2.6 s, at most 3 sounds at once, short silence before a big hit.
JOBS: transition = whoosh or slide; word or icon lands = pop; wrong = wrong or strike; right = correct or ding; build-up = riser then impact; feeling = sigh, gasp, sad_sting, heartbeat.
TIMING: time cues from VOICE words. A sound peaks after its start (whoosh peaks 0.18 s in), so start it that much early.
Sound names: list_toolbox. Unknown names are skipped and listed in the render report.
Not verified: the mix by ear.
