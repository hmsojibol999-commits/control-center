# script-direction
Use when: Any video from a plain script: decide emotion, pace, pause, pose, music, camera, sfx and colour for every line BEFORE writing HTML.

=== DIGEST ===
SCRIPT-DIRECTION. Table first, then HTML. Decide yourself. Read all: speakers, arc, 1-2 PEAK lines (only a peak gets slow-mo, push-in, sting).
One row per line: emotion (happy excited sad tender angry scared whisper serious funny tired; intensity 0.3-1.5), pace (rate %: sad -10..-20, excited +8..+15, teaching -5..-10), pause (0.35 normal; 0.8-1.2 after sad or peak; 0.15 fast comedy), face and pose, music (one mood per scene, 0.2), camera, sfx, colour look, slow.
Write rows as short text lines in your plan, then build.
RULES: not every effect on every line; at most one peak per 10 s; Chatterbox cannot laugh or sigh (use sfx); Bangla uses edge voices: emotion only as rate and pitch.
Per-field start numbers and FX names: full text. Not verified by ear.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:script-direction:full". Read it before building with this skill.
=== FULL ===
SCRIPT-DIRECTION. Turn the raw script into a direction table first, then build the HTML from the table. Decide yourself; do not ask the user.
STEP 1, read it all: who speaks (voice per person: male, female, child, old), the arc (setup, turn, end) and the 1-2 PEAK lines. Only a peak gets slow-mo, a push-in or a sting.
STEP 2, one row per spoken line:
emotion = voiceover style: happy excited sad tender angry scared whisper serious funny tired (or hook teach example calm cta). Intensity as sad:1.2 (0.3-1.5, default 1): quiet lines 0.6-0.8, peak 1.2-1.4.
pace = voiceover rate percent. Start points: sad or tired -10 to -20, excited or angry +8 to +15, teaching -5 to -10.
pause = seconds before the next line: normal 0.35, after a sad or peak line 0.8-1.2, before a surprise 0.6, fast comedy 0.15.
face and pose = FX.character emo:[[start,end,emotion]] with the same tag. Poses: sad think or idle, happy cheer clap jump, angry hips, love hug, scared idle, doubt shrug.
music = one mood per scene (happy sad tense epic calm funny romantic), change only at a turn, music_volume about 0.2 under voice.
camera = FX.cam: moments push to 1.3 on the peak line; hand 0.5-0.8 for fear or tension, 0 for calm.
sfx = sigh, gasp, sad_sting, tense_sting, heartbeat at the line start; room_tone or crickets as ambience.
colour = FX.grade look: sad or faded for loss and memory, tense, happy, romantic; ramp 1 s before the line, return at the turn.
slow = FX.timewarp at the peak only: rate 0.25 for 1.5-2 s or a 0.5-1 s freeze; only scene time uses it, voice and captions keep real t.
STEP 3, write the table as short text lines in your plan, for example: 3 | sad:1.2 | -15 | 1.0 | think + cry | sad music | push 1.3 | sad_sting | sad look. Then build.
RULES: not every effect on every line; calm lines around a peak make it bigger; at most one peak per 10 s; Chatterbox has no laugh or sigh voice, so use the sigh sfx; Bangla lines use edge voices, where emotion is only rate and pitch.
Not verified: the start numbers by ear, a full script-to-video run with this table (task 19).
